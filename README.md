# Gemini Veo Video Generation Script

A Python script for generating videos using Google's Gemini Veo API. Supports both text-to-video and image-to-video generation.

## Features

- **Text-to-Video**: Generate videos from text descriptions
- **Image-to-Video**: Animate still images with text prompts
- **Multiple Models**: Support for Veo 3.1, Veo 3.1 Fast, Veo 3.0, and Veo 2.0
- **Customizable Settings**: Control aspect ratio, resolution, duration, and more
- **Environment Variables**: Secure API key management with dotenv

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Key

Your API key is already configured in the `.env` file. If you need to change it:

1. Get your API key from: https://aistudio.google.com/apikey
2. Update the `.env` file:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```

## Usage

### Text-to-Video Generation

Generate a video from a text description:

```bash
python generate_video.py --mode text --prompt "A serene sunset over mountains with birds flying"
```

### Image-to-Video Generation

Animate an image with a text prompt:

```bash
python generate_video.py --mode image --image input.jpg --prompt "The scene comes to life with gentle wind and moving clouds"
```

## Advanced Options

### Custom Duration and Resolution

```bash
python generate_video.py --mode text --prompt "A cat playing piano" --duration 6 --resolution 720p
```

### Vertical Video (9:16 aspect ratio)

```bash
python generate_video.py --mode text --prompt "A smartphone app demo" --aspect-ratio 9:16
```

### Using Different Models

```bash
python generate_video.py --mode text --prompt "Fast generation test" --model veo-3.1-fast
```

### Negative Prompts

Exclude specific elements from the video:

```bash
python generate_video.py --mode text --prompt "A busy city street" --negative-prompt "cars, traffic"
```

### Custom Output Filename

```bash
python generate_video.py --mode text --prompt "Mountain landscape" --output my_video.mp4
```

## Command-Line Arguments

| Argument | Required | Default | Description |
|----------|----------|---------|-------------|
| `--mode` | Yes | - | Generation mode: `text` or `image` |
| `--prompt` | Yes | - | Text prompt describing the video |
| `--image` | For image mode | - | Path to input image |
| `--model` | No | `veo-3.1` | Model version: `veo-3.1`, `veo-3.1-fast`, `veo-3.0`, `veo-2.0` |
| `--aspect-ratio` | No | `16:9` | Aspect ratio: `16:9` or `9:16` |
| `--resolution` | No | `720p` | Resolution: `720p` or `1080p` (1080p only for 8s videos) |
| `--duration` | No | `8` | Duration in seconds: `4`, `6`, or `8` |
| `--negative-prompt` | No | - | Elements to exclude from the video |
| `--person-generation` | No | `allow_all` | Person generation policy: `allow_all` or `allow_adult` |
| `--output` | No | `generated_video.mp4` | Output video filename |
| `--poll-interval` | No | `10` | Polling interval in seconds |

## Examples

### Example 1: Basic Text-to-Video

```bash
python generate_video.py --mode text --prompt "A peaceful mountain lake at sunrise with mist rising from the water"
```

### Example 2: Image-to-Video with Custom Settings

```bash
python generate_video.py --mode image --image landscape.jpg --prompt "Gentle camera pan across the landscape" --duration 6 --output animated_landscape.mp4
```

### Example 3: Vertical Video for Social Media

```bash
python generate_video.py --mode text --prompt "A chef preparing a gourmet dish" --aspect-ratio 9:16 --duration 8 --output cooking_video.mp4
```

### Example 4: Fast Generation

```bash
python generate_video.py --mode text --prompt "A quick animation of a bouncing ball" --model veo-3.1-fast --duration 4
```

## Important Notes

- **Processing Time**: Video generation takes 11 seconds to 6 minutes depending on server load
- **Storage**: Generated videos are stored on the server for 2 days
- **Watermarking**: Output videos include SynthID watermarking
- **Region Restrictions**: Some person generation features may be restricted based on your region
- **1080p Limitation**: 1080p resolution is only available for 8-second videos

## Supported Image Formats

For image-to-video mode, the following formats are supported:
- JPEG (.jpg, .jpeg)
- PNG (.png)
- WebP (.webp)

## Troubleshooting

### API Key Error

If you see "GEMINI_API_KEY not found in environment variables":
1. Ensure the `.env` file exists in the same directory as the script
2. Verify the API key is correctly set in the `.env` file
3. Check that `python-dotenv` is installed

### Image Not Found

If you see "Image file not found":
1. Verify the image path is correct
2. Use absolute paths or ensure the image is in the current directory
3. Check file permissions

### Operation Timeout

If video generation times out:
1. Try again during off-peak hours
2. Consider using the `veo-3.1-fast` model for faster results
3. Reduce video duration or resolution

## API Documentation

For more information about the Gemini Veo API, visit:
https://ai.google.dev/gemini-api/docs/video

## License

This script is provided as-is for use with the Gemini API.
