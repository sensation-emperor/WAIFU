#include <jni.h>
#include <string>
#include <vector>
#include <android/log.h>
#include "whisper.h"

#define LOG_TAG "WhisperJNI"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define LOGW(...) __android_log_print(ANDROID_LOG_WARN, LOG_TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

extern "C" {

JNIEXPORT jlong JNICALL
Java_com_example_waifuphone_audio_WhisperSTT_initContext(JNIEnv* env, jobject thiz, jstring modelPath) {
    const char* path = env->GetStringUTFChars(modelPath, nullptr);
    LOGI("Initializing whisper context with model path: %s", path);
    
    struct whisper_context_params cparams = whisper_context_default_params();
    cparams.use_gpu = false;
    
    struct whisper_context* ctx = whisper_init_from_file_with_params(path, cparams);
    
    env->ReleaseStringUTFChars(modelPath, path);
    
    if (ctx == nullptr) {
        LOGE("Failed to initialize whisper context!");
        return 0L;
    }
    
    LOGI("Whisper context initialized successfully. Pointer: %p", ctx);
    return reinterpret_cast<jlong>(ctx);
}

JNIEXPORT jstring JNICALL
Java_com_example_waifuphone_audio_WhisperSTT_transcribe(JNIEnv* env, jobject thiz, jlong contextAddress, jfloatArray audioData) {
    struct whisper_context* ctx = reinterpret_cast<struct whisper_context*>(contextAddress);
    if (ctx == nullptr) {
        LOGE("Whisper context pointer is null!");
        return env->NewStringUTF("");
    }
    
    jfloat* samples = env->GetFloatArrayElements(audioData, nullptr);
    jsize len = env->GetArrayLength(audioData);
    
    LOGI("Received audio buffer of length %d. Running whisper_full...", len);
    
    struct whisper_full_params params = whisper_full_default_params(WHISPER_SAMPLING_GREEDY);
    params.n_threads = 4;
    params.print_special = false;
    params.print_progress = false;
    params.print_realtime = false;
    params.print_timestamps = false;
    params.language = "en";
    
    int result = whisper_full(ctx, params, samples, len);
    
    env->ReleaseFloatArrayElements(audioData, samples, JNI_ABORT);
    
    if (result != 0) {
        LOGE("whisper_full failed with code: %d", result);
        return env->NewStringUTF("");
    }
    
    std::string transcript = "";
    int n_segments = whisper_full_n_segments(ctx);
    LOGI("whisper_full completed successfully. Segments found: %d", n_segments);
    
    for (int i = 0; i < n_segments; ++i) {
        const char* text = whisper_full_get_segment_text(ctx, i);
        if (text) {
            transcript += text;
        }
    }
    
    LOGI("Final transcript: '%s'", transcript.c_str());
    return env->NewStringUTF(transcript.c_str());
}

JNIEXPORT void JNICALL
Java_com_example_waifuphone_audio_WhisperSTT_freeContext(JNIEnv* env, jobject thiz, jlong contextAddress) {
    struct whisper_context* ctx = reinterpret_cast<struct whisper_context*>(contextAddress);
    if (ctx != nullptr) {
        LOGI("Freeing whisper context pointer: %p", ctx);
        whisper_free(ctx);
    }
}

}
