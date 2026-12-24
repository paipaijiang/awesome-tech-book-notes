cmake_minimum_required(VERSION 3.21)
project(hip_matmul_profiling LANGUAGES CXX HIP)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_HIP_STANDARD 17)
set(CMAKE_HIP_STANDARD_REQUIRED ON)

add_executable(hip_matmul matmul.hip)
set_target_properties(hip_matmul PROPERTIES
  HIP_SEPARABLE_COMPILATION ON
)
