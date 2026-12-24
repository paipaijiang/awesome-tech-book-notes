#include <hip/hip_runtime.h>

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

#define HIP_CHECK(call)                                                        \
  do {                                                                         \
    hipError_t err__ = (call);                                                  \
    if (err__ != hipSuccess) {                                                  \
      std::cerr << "HIP error: " << hipGetErrorString(err__) << " at "          \
                << __FILE__ << ":" << __LINE__ << std::endl;                    \
      std::exit(EXIT_FAILURE);                                                  \
    }                                                                           \
  } while (0)

constexpr int TILE = 16;

__global__ void matmul_naive(const float* a, const float* b, float* c, int n) {
  const int col = blockIdx.x * blockDim.x + threadIdx.x;
  const int row = blockIdx.y * blockDim.y + threadIdx.y;
  if (row >= n || col >= n) return;

  float sum = 0.0f;
  for (int k = 0; k < n; ++k) {
    sum += a[row * n + k] * b[k * n + col];
  }
  c[row * n + col] = sum;
}

__global__ void matmul_tiled(const float* a, const float* b, float* c, int n) {
  __shared__ float tile_a[TILE][TILE];
  __shared__ float tile_b[TILE][TILE];

  const int tx = threadIdx.x;
  const int ty = threadIdx.y;
  const int row = blockIdx.y * TILE + ty;
  const int col = blockIdx.x * TILE + tx;

  float sum = 0.0f;
  const int tiles = (n + TILE - 1) / TILE;

  for (int t = 0; t < tiles; ++t) {
    const int a_col = t * TILE + tx;
    const int b_row = t * TILE + ty;

    tile_a[ty][tx] = (row < n && a_col < n) ? a[row * n + a_col] : 0.0f;
    tile_b[ty][tx] = (b_row < n && col < n) ? b[b_row * n + col] : 0.0f;

    __syncthreads();
    for (int k = 0; k < TILE; ++k) {
      sum += tile_a[ty][k] * tile_b[k][tx];
    }
    __syncthreads();
  }

  if (row < n && col < n) c[row * n + col] = sum;
}

__global__ void matmul_tiled_register_blocked(const float* __restrict__ a,
                                              const float* __restrict__ b,
                                              float* __restrict__ c, int n) {
  constexpr int OUT_TILE = 32, THREAD_TILE = 16;
  __shared__ float tile_a[OUT_TILE][OUT_TILE];
  __shared__ float tile_b[OUT_TILE][OUT_TILE];
  const int tx = threadIdx.x, ty = threadIdx.y;
  const int row0 = blockIdx.y * OUT_TILE + ty, row1 = row0 + THREAD_TILE;
  const int col0 = blockIdx.x * OUT_TILE + tx, col1 = col0 + THREAD_TILE;
  float sum00 = 0.0f, sum01 = 0.0f, sum10 = 0.0f, sum11 = 0.0f;
  const int tiles = (n + OUT_TILE - 1) / OUT_TILE;
  for (int t = 0; t < tiles; ++t) {
    const int base = t * OUT_TILE, ac0 = base + tx, ac1 = ac0 + THREAD_TILE;
    const int br0 = base + ty, br1 = br0 + THREAD_TILE;
    tile_a[ty][tx] = (row0 < n && ac0 < n) ? a[row0*n+ac0] : 0.0f;
    tile_a[ty][tx+THREAD_TILE] = (row0 < n && ac1 < n) ? a[row0*n+ac1] : 0.0f;
    tile_a[ty+THREAD_TILE][tx] = (row1 < n && ac0 < n) ? a[row1*n+ac0] : 0.0f;
    tile_a[ty+THREAD_TILE][tx+THREAD_TILE] = (row1 < n && ac1 < n) ? a[row1*n+ac1] : 0.0f;
    tile_b[ty][tx] = (br0 < n && col0 < n) ? b[br0*n+col0] : 0.0f;
    tile_b[ty][tx+THREAD_TILE] = (br0 < n && col1 < n) ? b[br0*n+col1] : 0.0f;
    tile_b[ty+THREAD_TILE][tx] = (br1 < n && col0 < n) ? b[br1*n+col0] : 0.0f;
    tile_b[ty+THREAD_TILE][tx+THREAD_TILE] = (br1 < n && col1 < n) ? b[br1*n+col1] : 0.0f;
    __syncthreads();
    #pragma unroll
    for (int k = 0; k < OUT_TILE; ++k) {
      const float a0=tile_a[ty][k], a1=tile_a[ty+THREAD_TILE][k];
      const float b0=tile_b[k][tx], b1=tile_b[k][tx+THREAD_TILE];
      sum00+=a0*b0; sum01+=a0*b1; sum10+=a1*b0; sum11+=a1*b1;
    }
    __syncthreads();
  }
  if (row0<n && col0<n) c[row0*n+col0]=sum00;
  if (row0<n && col1<n) c[row0*n+col1]=sum01;
  if (row1<n && col0<n) c[row1*n+col0]=sum10;
  if (row1<n && col1<n) c[row1*n+col1]=sum11;
}

void check_hip(hipError_t err, const char* what) {
  if (err != hipSuccess) {
    throw std::runtime_error(std::string(what) + ": " + hipGetErrorString(err));
  }
}

float run_kernel(int variant, const float* da, const float* db, float* dc,
                 int n, int warmup, int iters) {
  const dim3 block(TILE, TILE);
  const int output_tile = variant == 2 ? 32 : TILE;
  const dim3 grid((n + output_tile - 1) / output_tile,
                  (n + output_tile - 1) / output_tile);
  auto launch = [&]() {
    if (variant == 0) hipLaunchKernelGGL(matmul_naive, grid, block, 0, 0, da, db, dc, n);
    else if (variant == 1) hipLaunchKernelGGL(matmul_tiled, grid, block, 0, 0, da, db, dc, n);
    else hipLaunchKernelGGL(matmul_tiled_register_blocked, grid, block, 0, 0, da, db, dc, n);
    check_hip(hipGetLastError(), "kernel launch");
  };
  for (int i = 0; i < warmup; ++i) launch();
  check_hip(hipDeviceSynchronize(), "warmup synchronize");
  hipEvent_t start{}, stop{};
  check_hip(hipEventCreate(&start), "hipEventCreate start");
  check_hip(hipEventCreate(&stop), "hipEventCreate stop");
  check_hip(hipEventRecord(start, 0), "hipEventRecord start");
  for (int i = 0; i < iters; ++i) launch();
  check_hip(hipEventRecord(stop, 0), "hipEventRecord stop");
  check_hip(hipEventSynchronize(stop), "hipEventSynchronize");
  float elapsed_ms = 0.0f;
  check_hip(hipEventElapsedTime(&elapsed_ms, start, stop), "hipEventElapsedTime");
  check_hip(hipEventDestroy(start), "hipEventDestroy start");
  check_hip(hipEventDestroy(stop), "hipEventDestroy stop");
  return elapsed_ms / static_cast<float>(iters);
}

struct ValidationResult {
  float max_error;
  size_t checked_elements;
};

ValidationResult validate_output(const std::vector<float>& actual,
                                 const std::vector<float>& a,
                                 const std::vector<float>& b, int n) {
  const size_t total = static_cast<size_t>(n) * n;
  constexpr size_t MAX_CHECKS = 4096;
  const size_t checks = std::min(total, MAX_CHECKS);
  float max_error = 0.0f;

  // Validate every output for small matrices. For larger matrices, sample
  // evenly across the flattened output to keep CPU reference work bounded.
  for (size_t sample = 0; sample < checks; ++sample) {
    const size_t index = checks == total
                             ? sample
                             : sample * (total - 1) / (checks - 1);
    const int row = static_cast<int>(index / n);
    const int col = static_cast<int>(index % n);
    float expected = 0.0f;
    for (int k = 0; k < n; ++k) {
      expected += a[static_cast<size_t>(row) * n + k] *
                  b[static_cast<size_t>(k) * n + col];
    }
    max_error = std::max(max_error, std::fabs(actual[index] - expected));
  }
  return {max_error, checks};
}

int main(int argc, char** argv) {
  int n = 512;
  int warmup = 5;
  int iters = 20;

  try {
    for (int i = 1; i < argc; ++i) {
      const std::string arg = argv[i];
      if ((arg == "--n" || arg == "--warmup" || arg == "--iters") && i + 1 >= argc) {
        throw std::invalid_argument("missing value for " + arg);
      }
      if (arg == "--n") n = std::stoi(argv[++i]);
      else if (arg == "--warmup") warmup = std::stoi(argv[++i]);
      else if (arg == "--iters") iters = std::stoi(argv[++i]);
      else if (arg == "--help") {
        std::cout << "Usage: hip_matmul [--n N] [--warmup COUNT] [--iters COUNT]\n";
        return 0;
      } else {
        throw std::invalid_argument("unknown argument: " + arg);
      }
    }

    if (n <= 0 || warmup < 0 || iters <= 0) {
      throw std::invalid_argument("n and iters must be positive; warmup must be non-negative");
    }

    int device_count = 0;
    check_hip(hipGetDeviceCount(&device_count), "hipGetDeviceCount");
    if (device_count == 0) throw std::runtime_error("No HIP-compatible GPU detected");

    hipDeviceProp_t prop{};
    check_hip(hipGetDeviceProperties(&prop, 0), "hipGetDeviceProperties");
    std::cout << "GPU: " << prop.name << "\n"
              << "Compute units: " << prop.multiProcessorCount << "\n"
              << "Matrix: " << n << " x " << n << "\n"
              << "Warmup: " << warmup << ", iterations: " << iters << "\n";

    const size_t count = static_cast<size_t>(n) * n;
    const size_t bytes = count * sizeof(float);
    std::vector<float> a(count), b(count), c_naive(count), c_tiled(count), c_optimized(count);
    for (size_t i = 0; i < count; ++i) {
      a[i] = static_cast<float>((static_cast<int>(i % 17) - 8) * 0.125);
      b[i] = static_cast<float>((static_cast<int>(i % 13) - 6) * 0.2);
    }

    float *da = nullptr, *db = nullptr, *dc = nullptr;
    check_hip(hipMalloc(&da, bytes), "hipMalloc A");
    check_hip(hipMalloc(&db, bytes), "hipMalloc B");
    check_hip(hipMalloc(&dc, bytes), "hipMalloc C");
    check_hip(hipMemcpy(da, a.data(), bytes, hipMemcpyHostToDevice), "copy A");
    check_hip(hipMemcpy(db, b.data(), bytes, hipMemcpyHostToDevice), "copy B");

    const float naive_ms = run_kernel(0, da, db, dc, n, warmup, iters);
    check_hip(hipMemcpy(c_naive.data(), dc, bytes, hipMemcpyDeviceToHost), "copy naive result");

    const float tiled_ms = run_kernel(1, da, db, dc, n, warmup, iters);
    check_hip(hipMemcpy(c_tiled.data(), dc, bytes, hipMemcpyDeviceToHost), "copy tiled result");

    const float optimized_ms = run_kernel(2, da, db, dc, n, warmup, iters);
    check_hip(hipMemcpy(c_optimized.data(), dc, bytes, hipMemcpyDeviceToHost), "copy optimized result");
    const auto naive_validation = validate_output(c_naive, a, b, n);
    const auto tiled_validation = validate_output(c_tiled, a, b, n);
    const float naive_error = naive_validation.max_error;
    const float tiled_error = tiled_validation.max_error;
    const auto optimized_validation = validate_output(c_optimized, a, b, n);
    const float optimized_error = optimized_validation.max_error;
    constexpr float tolerance = 1e-3f;
    const bool naive_ok = naive_error <= tolerance;
    const bool tiled_ok = tiled_error <= tolerance;
    const bool optimized_ok = optimized_error <= tolerance;

    const double operations = 2.0 * static_cast<double>(n) * n * n;
    const double naive_gflops = operations / (naive_ms * 1.0e6);
    const double tiled_gflops = operations / (tiled_ms * 1.0e6);
    const double optimized_gflops = operations / (optimized_ms * 1.0e6);
    const double speedup = static_cast<double>(naive_ms) / tiled_ms;
    const double optimized_speedup = static_cast<double>(tiled_ms) / optimized_ms;

    std::cout << std::fixed << std::setprecision(4)
              << "\n[Naive]\nAverage kernel time: " << naive_ms << " ms\n"
              << "Estimated throughput: " << naive_gflops << " GFLOP/s\n"
              << "Max absolute error (sampled): " << naive_error << "\n"
              << "Outputs checked: " << naive_validation.checked_elements << "\n"
              << "Correct: " << (naive_ok ? "yes" : "NO") << "\n"
              << "\n[Tiled LDS]\nAverage kernel time: " << tiled_ms << " ms\n"
              << "Estimated throughput: " << tiled_gflops << " GFLOP/s\n"
              << "Max absolute error (sampled): " << tiled_error << "\n"
              << "Outputs checked: " << tiled_validation.checked_elements << "\n"
              << "Correct: " << (tiled_ok ? "yes" : "NO") << "\n"
              << "\n[Register-blocked Tiled LDS]\n"
              << "Average kernel time: " << optimized_ms << " ms\n"
              << "Estimated throughput: " << optimized_gflops << " GFLOP/s\n"
              << "Max absolute error (sampled): " << optimized_error << "\n"
              << "Outputs checked: " << optimized_validation.checked_elements << "\n"
              << "Correct: " << (optimized_ok ? "yes" : "NO") << "\n"
              << "\nTiled speedup over naive: " << speedup << "x\n"
              << "Register-blocked speedup over tiled: " << optimized_speedup << "x\n";

    check_hip(hipFree(da), "hipFree A");
    check_hip(hipFree(db), "hipFree B");
    check_hip(hipFree(dc), "hipFree C");
    return (naive_ok && tiled_ok && optimized_ok) ? EXIT_SUCCESS : EXIT_FAILURE;
  } catch (const std::exception& ex) {
    std::cerr << "Error: " << ex.what() << "\n";
    return EXIT_FAILURE;
  }
}
