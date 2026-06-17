cmake_minimum_required(VERSION 3.22.1)
project("whisper_jni")

# Declare libwhisper.so as an imported shared library
add_library(whisper SHARED IMPORTED)
set_target_properties(whisper PROPERTIES IMPORTED_LOCATION
    ${CMAKE_SOURCE_DIR}/../jniLibs/${ANDROID_ABI}/libwhisper.so)

# Create our whisper JNI shared library from whisper-jni.cpp
add_library(whisper_jni SHARED whisper-jni.cpp)

# Include current directory (containing headers)
target_include_directories(whisper_jni PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})

# Link the JNI library against libwhisper and standard Android system libraries
target_link_libraries(whisper_jni
    whisper
    android
    log)
