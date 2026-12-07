# Third-party models, fonts and libraries

Nothing in this list is stored in the repository. `coldopen setup` downloads the models and the font to a cache on
your machine and checks each file against the SHA-256 below. Each has its own licence, which applies to your use of it.
The model and font licences were read from their upstream pages on 2026-12-07; the library licences are as their
projects state them.

## Models

| Used for | File | Source | Licence | SHA-256 |
|---|---|---|---|---|
| Finding faces, to frame each speaker | `face_detection_yunet_2023mar.onnx` (YuNet) | https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet | MIT (c) 2020 Shiqi Yu | `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4` |
| Upscaling the picture (optional) | `model.onnx` (Real-ESRGAN realesr-general-x4v3, ONNX conversion) | https://huggingface.co/vlad-grig/realesr-general-x4v3-onnx ; original model https://github.com/xinntao/Real-ESRGAN | BSD 3-Clause (c) 2021 Xintao Wang | `7b10e80021ec3e0ff35017ae5022791879d93a799b2e201e1010a37510202266` |
| Removing background noise under speech (optional) | `denoiser_model.onnx` inside `DeepFilterNet3_torchDF_onnx.tar` (DeepFilterNet3, streaming ONNX export) | https://github.com/grazder/DeepFilterNet/tree/torchDF_main ; original https://github.com/Rikorose/DeepFilterNet | MIT or Apache-2.0, at your choice (c) 2021 Hendrik Schröter | `b758c49d6708a5b7979e3de185705a8a4915076c862fb17b1b304d9a72b75cdc` |

If a source address stops working: the upscaler can be converted again from the original Real-ESRGAN weights with the
script in the Hugging Face repository above, and the noise-reduction model can be exported again with the `torchDF`
code in the fork above. Any file with the same SHA-256 is the same file.

## Font

| Used for | File | Source | Licence |
|---|---|---|---|
| Default typeface for Persian and Arabic-script text (it also covers Latin) | Vazirmatn v33.003 | https://github.com/rastikerdar/vazirmatn | SIL Open Font License 1.1 |

You can use any font you have the right to use; set it in your `project.json`.

## Tools and libraries

| What | Licence | Note |
|---|---|---|
| ffmpeg | LGPL or GPL depending on the build | Called as a separate program. You need a build with libass for text. The `imageio-ffmpeg` package bundles one. |
| NumPy, SciPy | BSD 3-Clause | |
| OpenCV (`opencv-python`) | Apache-2.0 | |
| ONNX Runtime | MIT | |
| imageio-ffmpeg | BSD 2-Clause | |
| faster-whisper (optional) | MIT | Only if you choose local transcription. Its models have their own licences. |
| Soniox API (optional) | Commercial service | Only if you choose it for transcription. Your audio is sent to Soniox under their terms. |

## Music

No music is included. A track you use has its own licence; many free ones require a credit line in your video's
description. `coldopen` writes that line into the cue sheet from what you put in your edit list.
