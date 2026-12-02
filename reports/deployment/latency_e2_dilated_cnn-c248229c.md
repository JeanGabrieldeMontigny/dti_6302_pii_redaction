# Browser latency: e2_dilated_cnn-c248229c

200 validation prompts (median 765 characters), timed with the web app's redactor in headless Chromium on Darwin arm64. Target: p95 below 500 ms.

| Setting | Renderer | p50 ms | p95 ms | max ms | Load + warm-up ms | Meets target |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| gpu | ANGLE (Apple, ANGLE Metal Renderer: Apple M6, Unspecified Version) | 6.7 | 16.7 | 50.2 | 89 | yes |
| software | ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (LLVM 10.0.0) (0x0000C0DE)), SwiftShader driver) | 60.3 | 181.2 | 1002.8 | 1992 | yes |

The rare maximum is TF.js compiling GPU shaders the first time a new batch shape (number
of 512-character windows) appears; p95 excludes it.
