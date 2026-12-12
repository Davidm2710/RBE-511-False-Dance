cmake_minimum_required(VERSION 3.16)
project(bee_visualization LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
find_package(ARGoS REQUIRED)
find_package(Qt6 REQUIRED COMPONENTS Widgets OpenGL OpenGLWidgets)
find_package(OpenGL REQUIRED)
add_library(bee_visualization MODULE bee_visualization.cpp)
target_include_directories(bee_visualization PRIVATE ${ARGOS_INCLUDE_DIRS} ${ARGOS_QTOPENGL_INCLUDE_DIRS})
target_link_directories(bee_visualization PRIVATE ${ARGOS_LIBRARY_DIR})
target_link_libraries(bee_visualization PRIVATE
    argos3core_simulator argos3plugin_simulator_footbot
    argos3plugin_simulator_qtopengl
    Qt6::Widgets Qt6::OpenGL Qt6::OpenGLWidgets OpenGL::GL)
