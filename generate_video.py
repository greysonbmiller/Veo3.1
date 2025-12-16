"""
Gemini Veo Video Generation Script
Supports both text-to-video and image-to-video generation using official Google Generative AI SDK
"""

import os
import time
import argparse
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from google.genai import types
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Load environment variables
load_dotenv()

# API Configuration
API_KEY = os.getenv('GEMINI_API_KEY')

# Model options
MODELS = {
    'veo-3.1': 'veo-3.1-generate-preview',
    'veo-3.1-fast': 'veo-3.1-fast-generate-preview',
    'veo-3.0': 'veo-3.0-generate-001',
    'veo-2.0': 'veo-2.0-generate-001'
}


def get_timestamped_output_path(output_filename):
    """
    Create output directory and generate timestamped filename.

    Args:
        output_filename: Original filename (e.g., 'video.mp4')

    Returns:
        Full path with timestamp in output directory
    """
    # Create output directory if it doesn't exist
    output_dir = 'output'
    os.makedirs(output_dir, exist_ok=True)

    # Get timestamp
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')

    # Split filename and extension
    name, ext = os.path.splitext(output_filename)

    # Create timestamped filename
    timestamped_filename = f"{name}_{timestamp}{ext}"

    # Return full path
    return os.path.join(output_dir, timestamped_filename)


def generate_video_from_text(
    client,
    prompt,
    model='veo-3.1-generate-preview',
    aspect_ratio='9:16',
    resolution='720p',
    duration_seconds=8,
    negative_prompt=None,
    person_generation='allow_all',
    output_path='generated_video.mp4',
    poll_interval=10
):
    """
    Generate video from text prompt.

    Args:
        client: Initialized genai.Client
        prompt: Text description of the video
        model: Model ID to use
        aspect_ratio: '16:9' or '9:16'
        resolution: '720p' or '1080p' (1080p only for 8-second videos)
        duration_seconds: 4, 6, or 8
        negative_prompt: Elements to exclude
        person_generation: 'allow_all' or 'allow_adult'
        output_path: Path to save the generated video
        poll_interval: Seconds between polls

    Returns:
        Path to the saved video file
    """
    print(f"Generating video from text using {model}...")
    print(f"Prompt: {prompt}")
    print(f"Config: {aspect_ratio}, {resolution}, {duration_seconds}s")

    # Generate video with parameters
    kwargs = {
        'model': model,
        'prompt': prompt,
    }

    # Add optional parameters if they differ from defaults
    if aspect_ratio != '9:16':
        kwargs['aspect_ratio'] = aspect_ratio
    if resolution != '720p':
        kwargs['resolution'] = resolution
    if duration_seconds != 8:
        kwargs['duration_seconds'] = duration_seconds
    if person_generation != 'allow_all':
        kwargs['person_generation'] = person_generation
    if negative_prompt:
        kwargs['negative_prompt'] = negative_prompt

    operation = client.models.generate_videos(**kwargs)

    # Poll the operation status until the video is ready
    print("\nPolling operation...")
    print("This may take a while (11 seconds to 6 minutes)...")
    start_time = time.time()

    while not operation.done:
        elapsed_time = time.time() - start_time
        print(f"  Still processing... ({elapsed_time:.1f}s elapsed)")
        time.sleep(poll_interval)
        operation = client.operations.get(operation)

    elapsed_time = time.time() - start_time
    print(f"\nOperation completed in {elapsed_time:.1f} seconds!")

    # Check if the operation was successful
    if not hasattr(operation, 'response') or operation.response is None:
        # Check if there's an error in the operation
        if hasattr(operation, 'error') and operation.error:
            raise Exception(f"Operation failed: {operation.error}")
        raise Exception("Operation completed but no response received. The content may have been filtered.")

    if not hasattr(operation.response, 'generated_videos') or operation.response.generated_videos is None:
        # Print the full response for debugging
        print(f"\nDebug - Full operation object attributes: {dir(operation)}")
        print(f"\nDebug - Response object: {operation.response}")
        if hasattr(operation, 'metadata'):
            print(f"Debug - Metadata: {operation.metadata}")
        raise Exception("Operation completed but no videos were generated. This may be due to content filtering or policy violations.")

    if len(operation.response.generated_videos) == 0:
        raise Exception("Operation completed but generated_videos list is empty. The content may have been filtered.")

    # Download the generated video
    generated_video = operation.response.generated_videos[0]

    # Create timestamped output path
    final_output_path = get_timestamped_output_path(output_path)

    print(f"\nDownloading video...")
    client.files.download(file=generated_video.video)
    generated_video.video.save(final_output_path)

    return final_output_path


def generate_video_from_image(
    client,
    image_path,
    prompt,
    model='veo-3.1-generate-preview',
    aspect_ratio='9:16',
    resolution='720p',
    duration_seconds=8,
    negative_prompt=None,
    person_generation='allow_all',
    output_path='generated_video.mp4',
    poll_interval=10
):
    """
    Generate video from image and prompt.

    Args:
        client: Initialized genai.Client
        image_path: Path to the initial frame image
        prompt: Text description of the video animation
        model: Model ID to use
        aspect_ratio: '16:9' or '9:16'
        resolution: '720p' or '1080p'
        duration_seconds: 4, 6, or 8
        negative_prompt: Elements to exclude
        person_generation: 'allow_all' or 'allow_adult'
        output_path: Path to save the generated video
        poll_interval: Seconds between polls

    Returns:
        Path to the saved video file
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")

    print(f"Generating video from image using {model}...")
    print(f"Image: {image_path}")
    print(f"Prompt: {prompt}")
    print(f"Config: {aspect_ratio}, {resolution}, {duration_seconds}s")

    # Load the image file
    print("\nLoading image...")

    # Read the image file as bytes
    with open(image_path, 'rb') as f:
        image_bytes = f.read()

    # Determine MIME type
    ext = os.path.splitext(image_path)[1].lower()
    mime_types = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.webp': 'image/webp'
    }
    mime_type = mime_types.get(ext, 'image/jpeg')

    # Create Image object
    image_obj = types.Image(
        image_bytes=image_bytes,
        mime_type=mime_type
    )

    # Generate video with parameters
    kwargs = {
        'model': model,
        'prompt': prompt,
        'image': image_obj,
    }

    # Add optional parameters if they differ from defaults
    if aspect_ratio !='9:16':
        kwargs['aspect_ratio'] = aspect_ratio
    if resolution != '720p':
        kwargs['resolution'] = resolution
    if duration_seconds != 8:
        kwargs['duration_seconds'] = duration_seconds
    if person_generation != 'allow_all':
        kwargs['person_generation'] = person_generation
    if negative_prompt:
        kwargs['negative_prompt'] = negative_prompt

    operation = client.models.generate_videos(**kwargs)

    # Poll the operation status until the video is ready
    print("\nPolling operation...")
    print("This may take a while (11 seconds to 6 minutes)...")
    start_time = time.time()

    while not operation.done:
        elapsed_time = time.time() - start_time
        print(f"  Still processing... ({elapsed_time:.1f}s elapsed)")
        time.sleep(poll_interval)
        operation = client.operations.get(operation)

    elapsed_time = time.time() - start_time
    print(f"\nOperation completed in {elapsed_time:.1f} seconds!")

    # Check if the operation was successful
    if not hasattr(operation, 'response') or operation.response is None:
        # Check if there's an error in the operation
        if hasattr(operation, 'error') and operation.error:
            raise Exception(f"Operation failed: {operation.error}")
        raise Exception("Operation completed but no response received. The content may have been filtered.")

    if not hasattr(operation.response, 'generated_videos') or operation.response.generated_videos is None:
        # Print the full response for debugging
        print(f"\nDebug - Full operation object attributes: {dir(operation)}")
        print(f"\nDebug - Response object: {operation.response}")
        if hasattr(operation, 'metadata'):
            print(f"Debug - Metadata: {operation.metadata}")
        raise Exception("Operation completed but no videos were generated. This may be due to content filtering or policy violations.")

    if len(operation.response.generated_videos) == 0:
        raise Exception("Operation completed but generated_videos list is empty. The content may have been filtered.")

    # Download the generated video
    generated_video = operation.response.generated_videos[0]

    # Create timestamped output path
    final_output_path = get_timestamped_output_path(output_path)

    print(f"\nDownloading video...")
    client.files.download(file=generated_video.video)
    generated_video.video.save(final_output_path)

    return final_output_path


def generate_single_video_wrapper(prompt_file, client, model, aspect_ratio, resolution,
                                  duration_seconds, negative_prompt, person_generation,
                                  poll_interval, print_lock):
    """
    Wrapper function to generate a single video from a prompt file.
    Used for parallel processing.

    Args:
        prompt_file: Path object for the prompt file
        client: Initialized genai.Client
        model: Model ID to use
        aspect_ratio: '16:9' or '9:16'
        resolution: '720p' or '1080p'
        duration_seconds: 4, 6, or 8
        negative_prompt: Elements to exclude
        person_generation: 'allow_all' or 'allow_adult'
        poll_interval: Seconds between polls
        print_lock: Threading lock for synchronized printing

    Returns:
        Tuple of (prompt_name, output_path, error_msg)
    """
    prompt_name = prompt_file.name

    try:
        # Read prompt from file
        with open(prompt_file, 'r', encoding='utf-8') as f:
            prompt_text = f.read().strip()

        if not prompt_text:
            with print_lock:
                print(f"\n⚠ WARNING: Skipping empty prompt file: {prompt_name}")
            return (prompt_name, None, "Empty prompt file")

        # Generate output filename based on prompt filename
        output_filename = prompt_file.stem + '.mp4'

        with print_lock:
            print(f"\n{'='*60}")
            print(f"🎬 Starting generation: {prompt_name}")
            print(f"{'='*60}")

        # Generate video
        output_path = generate_video_from_text(
            client=client,
            prompt=prompt_text,
            model=model,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
            duration_seconds=duration_seconds,
            negative_prompt=negative_prompt,
            person_generation=person_generation,
            output_path=output_filename,
            poll_interval=poll_interval
        )

        with print_lock:
            print(f"\n✓ Successfully generated: {prompt_name} -> {output_path}")

        return (prompt_name, output_path, None)

    except Exception as e:
        error_msg = str(e)
        with print_lock:
            print(f"\n✗ Failed to generate video for {prompt_name}")
            print(f"  Error: {error_msg}")

        return (prompt_name, None, error_msg)


def process_prompt_folder(
    client,
    folder_path,
    model='veo-3.1-generate-preview',
    aspect_ratio='9:16',
    resolution='720p',
    duration_seconds=8,
    negative_prompt=None,
    person_generation='allow_all',
    poll_interval=10,
    max_workers=3
):
    """
    Process all prompt files in a folder and generate videos for each.
    Supports both sequential and parallel processing.

    Args:
        client: Initialized genai.Client
        folder_path: Path to folder containing prompt files
        model: Model ID to use
        aspect_ratio: '16:9' or '9:16'
        resolution: '720p' or '1080p'
        duration_seconds: 4, 6, or 8
        negative_prompt: Elements to exclude
        person_generation: 'allow_all' or 'allow_adult'
        poll_interval: Seconds between polls
        max_workers: Number of parallel workers (1 for sequential, >1 for parallel)

    Returns:
        Tuple of (successful_videos, failed_videos) lists
    """
    if not os.path.isdir(folder_path):
        raise ValueError(f"Folder not found: {folder_path}")

    # Find all .md files in the folder
    prompt_files = sorted(Path(folder_path).glob('*.md'))

    if not prompt_files:
        raise ValueError(f"No .md files found in folder: {folder_path}")

    print(f"\n{'='*60}")
    print(f"Found {len(prompt_files)} prompt file(s) to process")
    print(f"Mode: {'PARALLEL' if max_workers > 1 else 'SEQUENTIAL'} ({max_workers} worker{'s' if max_workers > 1 else ''})")
    print(f"{'='*60}\n")

    successful_videos = []
    failed_videos = []

    # Create a lock for synchronized printing
    print_lock = threading.Lock()

    if max_workers == 1:
        # Sequential processing
        for idx, prompt_file in enumerate(prompt_files, 1):
            print(f"\n{'='*60}")
            print(f"Processing {idx}/{len(prompt_files)}: {prompt_file.name}")
            print(f"{'='*60}\n")

            prompt_name, output_path, error_msg = generate_single_video_wrapper(
                prompt_file, client, model, aspect_ratio, resolution,
                duration_seconds, negative_prompt, person_generation,
                poll_interval, print_lock
            )

            if error_msg:
                failed_videos.append((prompt_name, error_msg))
            else:
                successful_videos.append((prompt_name, output_path))

            # Add a small delay between requests in sequential mode
            if idx < len(prompt_files):
                print(f"\nWaiting 2 seconds before next generation...")
                time.sleep(2)
    else:
        # Parallel processing
        print(f"🚀 Starting parallel generation with {max_workers} workers...\n")

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_prompt = {
                executor.submit(
                    generate_single_video_wrapper,
                    prompt_file, client, model, aspect_ratio, resolution,
                    duration_seconds, negative_prompt, person_generation,
                    poll_interval, print_lock
                ): prompt_file for prompt_file in prompt_files
            }

            # Process completed tasks as they finish
            for idx, future in enumerate(as_completed(future_to_prompt), 1):
                prompt_name, output_path, error_msg = future.result()

                if error_msg:
                    failed_videos.append((prompt_name, error_msg))
                else:
                    successful_videos.append((prompt_name, output_path))

                with print_lock:
                    print(f"\n📊 Progress: {idx}/{len(prompt_files)} completed")

    return successful_videos, failed_videos


def main():
    parser = argparse.ArgumentParser(
        description='Generate videos using Gemini Veo API',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Text-to-video with inline prompt
  python generate_video.py --mode text --prompt "A serene sunset over mountains"

  # Text-to-video reading from prompt.md file
  python generate_video.py --mode text --prompt prompt.md

  # Batch process all prompts in a folder (sequential)
  python generate_video.py --mode text --prompt-folder ./prompts

  # Batch process with parallel generation (3 videos at once)
  python generate_video.py --mode text --prompt-folder ./prompts --max-workers 3

  # Image-to-video
  python generate_video.py --mode image --image input.jpg --prompt "The scene comes to life with gentle motion"

  # Custom settings
  python generate_video.py --mode text --prompt "A cat playing piano" --duration 6 --aspect-ratio 9:16 --resolution 720p
        """
    )

    parser.add_argument('--mode', choices=['text', 'image'], required=True,
                        help='Generation mode: text-to-video or image-to-video')
    parser.add_argument('--prompt', type=str,
                        help='Text prompt describing the video, or path to a file containing the prompt (e.g., prompt.md)')
    parser.add_argument('--prompt-folder', type=str,
                        help='Path to folder containing multiple prompt files (.md). Processes all prompts sequentially.')
    parser.add_argument('--image', type=str,
                        help='Path to input image (required for image-to-video mode)')
    parser.add_argument('--model', choices=list(MODELS.keys()), default='veo-3.1',
                        help='Model version to use (default: veo-3.1)')
    parser.add_argument('--aspect-ratio', choices=['16:9', '9:16'], default='9:16',
                        help='Aspect ratio (default: 9:16)')
    parser.add_argument('--resolution', choices=['720p', '1080p'], default='720p',
                        help='Resolution (default: 720p, 1080p only for 8s videos)')
    parser.add_argument('--duration', type=int, choices=[4, 6, 8], default=8,
                        help='Duration in seconds (default: 8)')
    parser.add_argument('--negative-prompt', type=str,
                        help='Elements to exclude from the video')
    parser.add_argument('--person-generation', choices=['allow_all', 'allow_adult'],
                        default='allow_all',
                        help='Person generation policy (default: allow_all)')
    parser.add_argument('--output', type=str, default='generated_video.mp4',
                        help='Output video filename (default: generated_video.mp4, ignored when using --prompt-folder)')
    parser.add_argument('--poll-interval', type=int, default=10,
                        help='Polling interval in seconds (default: 10)')
    parser.add_argument('--max-workers', type=int, default=1,
                        help='Number of parallel workers for batch processing (default: 1 for sequential, recommended: 3-5 for parallel)')

    args = parser.parse_args()

    # Validate arguments
    if args.prompt_folder and args.prompt:
        parser.error("Cannot specify both --prompt and --prompt-folder")

    if not args.prompt_folder and not args.prompt:
        parser.error("Must specify either --prompt or --prompt-folder")

    # Validate image argument for image-to-video mode
    if args.mode == 'image' and not args.image:
        parser.error("--image is required when using image-to-video mode")

    # Batch mode not supported for image-to-video yet
    if args.mode == 'image' and args.prompt_folder:
        parser.error("--prompt-folder is only supported for text-to-video mode currently")

    # Validate API key
    if not API_KEY:
        print("ERROR: GEMINI_API_KEY not found in environment variables")
        print("Please set your API key in the .env file")
        return 1

    try:
        # Initialize the client
        client = genai.Client(api_key=API_KEY)

        # Get model ID
        model_id = MODELS.get(args.model, MODELS['veo-3.1'])

        # Batch processing mode
        if args.prompt_folder:
            successful_videos, failed_videos = process_prompt_folder(
                client=client,
                folder_path=args.prompt_folder,
                model=model_id,
                aspect_ratio=args.aspect_ratio,
                resolution=args.resolution,
                duration_seconds=args.duration,
                negative_prompt=args.negative_prompt,
                person_generation=args.person_generation,
                poll_interval=args.poll_interval,
                max_workers=args.max_workers
            )

            # Print summary
            print("\n" + "="*60)
            print("BATCH PROCESSING COMPLETE")
            print("="*60)
            print(f"\nTotal prompts processed: {len(successful_videos) + len(failed_videos)}")
            print(f"Successful: {len(successful_videos)}")
            print(f"Failed: {len(failed_videos)}")

            if successful_videos:
                print("\n✓ Successfully generated videos:")
                for prompt_name, output_path in successful_videos:
                    print(f"  • {prompt_name} -> {output_path}")

            if failed_videos:
                print("\n✗ Failed videos:")
                for prompt_name, error in failed_videos:
                    print(f"  • {prompt_name}")
                    print(f"    Error: {error}")

            print("\nNote: Videos are stored on the server for 2 days.")

            return 1 if failed_videos else 0

        # Single prompt mode
        else:
            # Check if prompt is a file path and read from it
            if os.path.isfile(args.prompt):
                print(f"Reading prompt from file: {args.prompt}")
                with open(args.prompt, 'r', encoding='utf-8') as f:
                    args.prompt = f.read().strip()
            elif args.prompt == 'prompt.md' or not args.prompt:
                # If prompt.md is specified or prompt is empty, try to read from prompt.md
                prompt_file = 'prompt.md'
                if os.path.isfile(prompt_file):
                    print(f"Reading prompt from file: {prompt_file}")
                    with open(prompt_file, 'r', encoding='utf-8') as f:
                        args.prompt = f.read().strip()
                elif not args.prompt:
                    parser.error("No prompt provided and prompt.md file not found")

            # Generate video based on mode
            if args.mode == 'text':
                output_path = generate_video_from_text(
                    client=client,
                    prompt=args.prompt,
                    model=model_id,
                    aspect_ratio=args.aspect_ratio,
                    resolution=args.resolution,
                    duration_seconds=args.duration,
                    negative_prompt=args.negative_prompt,
                    person_generation=args.person_generation,
                    output_path=args.output,
                    poll_interval=args.poll_interval
                )
            else:  # image mode
                output_path = generate_video_from_image(
                    client=client,
                    image_path=args.image,
                    prompt=args.prompt,
                    model=model_id,
                    aspect_ratio=args.aspect_ratio,
                    resolution=args.resolution,
                    duration_seconds=args.duration,
                    negative_prompt=args.negative_prompt,
                    person_generation=args.person_generation,
                    output_path=args.output,
                    poll_interval=args.poll_interval
                )

            print("\n" + "="*50)
            print("SUCCESS! Video generation completed.")
            print("="*50)
            print(f"Output file: {output_path}")
            print("\nNote: Videos are stored on the server for 2 days.")

    except Exception as e:
        print(f"\nERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
