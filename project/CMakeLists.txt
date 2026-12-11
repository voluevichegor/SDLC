cmake_minimum_required(VERSION 3.20)
project(KeyNest VERSION 0.2.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(keynest_core STATIC
    core/src/vault_header.cpp
    core/src/atomic_writer.cpp
    core/src/backoff_policy.cpp
    core/src/vault_model.cpp
    core/src/strength_evaluator.cpp
    core/src/logger.cpp
    core/src/crypto_provider.cpp
    core/src/profile_store.cpp
    core/src/vault_repository.cpp
    core/src/unlock_service.cpp
)

target_include_directories(keynest_core PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/core/include
)

if(MSVC)
    target_compile_options(keynest_core PRIVATE /W4 /utf-8)
else()
    target_compile_options(keynest_core PRIVATE -Wall -Wextra -Wpedantic)
endif()

add_executable(list_entries
    examples/list-entries/main.cpp
)
target_link_libraries(list_entries PRIVATE keynest_core)
if(MSVC)
    target_compile_options(list_entries PRIVATE /W4 /utf-8)
else()
    target_compile_options(list_entries PRIVATE -Wall -Wextra -Wpedantic)
endif()

enable_testing()

add_executable(keynest_tests
    tests/test_main.cpp
)
target_link_libraries(keynest_tests PRIVATE keynest_core)
if(MSVC)
    target_compile_options(keynest_tests PRIVATE /W4 /utf-8)
else()
    target_compile_options(keynest_tests PRIVATE -Wall -Wextra -Wpedantic)
endif()

add_test(NAME KeyNestCoreUnitTests COMMAND keynest_tests)
