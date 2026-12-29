cmake_minimum_required(VERSION 3.16)
project(buildguard_app CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
add_compile_options(-Wall -Wextra)

# The logic lives in a library so both the service and the tests can use it.
add_library(router src/router.cpp)
target_include_directories(router PUBLIC src)

# The program that runs in production.
add_executable(service src/main.cpp)
target_link_libraries(service PRIVATE router)

# The tests. Run them with: ctest --output-on-failure
enable_testing()
add_executable(router_tests tests/test_router.cpp)
target_link_libraries(router_tests PRIVATE router)
add_test(NAME router_tests COMMAND router_tests)
