#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test the actual download and conversion workflow with a real YouTube video.
"""

import sys
import time
from pathlib import Path

# Set UTF-8 encoding for Windows console
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from youtube_slow import YouTubeSlowDownloader


def test_download_and_conversion():
    """Test the full download and conversion workflow."""
    print("=" * 60)
    print("TEST: Download and Conversion Workflow")
    print("=" * 60)
    print()
    
    downloader = YouTubeSlowDownloader(output_dir="output", slow_factor=0.8)
    
    # Use a short, reliable video for testing
    test_url = "https://www.youtube.com/watch?v=7ccH8u8fj8Y"
    test_title = "Best of lofi hip hop 2025"
    
    print(f"Testing with: {test_title}")
    print(f"URL: {test_url}")
    print()
    
    def progress_callback(progress):
        status = progress.get('status', 'Processing')
        pct = progress.get('progress', 0)
        print(f"  [{pct}%] {status}")
    
    print("Starting download and conversion...")
    start_time = time.time()
    
    result = downloader.download_and_slow(test_url, test_title, progress_callback)
    
    elapsed = time.time() - start_time
    
    print()
    if result:
        print(f"✓ SUCCESS: Download and conversion completed in {elapsed:.1f}s")
        print(f"  Output file: {result}")
        
        # Verify file exists
        output_path = Path(result)
        if output_path.exists():
            file_size = output_path.stat().st_size / (1024 * 1024)  # MB
            print(f"  File size: {file_size:.2f} MB")
            print(f"  File exists: Yes")
            print()
            return True
        else:
            print(f"  File exists: No (ERROR)")
            print()
            return False
    else:
        print(f"✗ FAILED: Download and conversion failed after {elapsed:.1f}s")
        print()
        return False


def test_slow_down_audio():
    """Test the slow_down_audio function directly."""
    print("=" * 60)
    print("TEST: FFmpeg Slow Down Function")
    print("=" * 60)
    print()
    
    downloader = YouTubeSlowDownloader(output_dir="output", slow_factor=0.8)
    
    # Check if we have a test file to work with
    output_dir = Path("output")
    mp3_files = list(output_dir.glob("*.mp3"))
    
    if mp3_files:
        test_input = mp3_files[0]
        test_output = output_dir / "test_slow_output.mp3"
        
        print(f"Input file: {test_input.name}")
        print(f"Output file: {test_output.name}")
        print()
        
        result = downloader._slow_down_audio(str(test_input), str(test_output))
        
        if result:
            print("✓ FFmpeg conversion successful")
            
            if test_output.exists():
                file_size = test_output.stat().st_size / (1024 * 1024)  # MB
                print(f"  Output file size: {file_size:.2f} MB")
                
                # Clean up test file
                test_output.unlink()
                print(f"  Cleaned up test file")
                print()
                return True
            else:
                print("  Output file not created (ERROR)")
                print()
                return False
        else:
            print("✗ FFmpeg conversion failed")
            print()
            return False
    else:
        print("No MP3 files found in output directory for testing")
        print("Skipping this test - run download test first")
        print()
        return None


def main():
    """Run all workflow tests."""
    print("\n")
    print("*" * 60)
    print("YouTube Slow Downloader - Workflow Tests")
    print("*" * 60)
    print()
    
    results = []
    
    # Test slow down function first (if we have files)
    result = test_slow_down_audio()
    if result is not None:
        results.append(("FFmpeg Slow Down Function", result))
    
    # Test full download and conversion workflow
    results.append(("Download and Conversion Workflow", test_download_and_conversion()))
    
    # Print summary
    print("=" * 60)
    print("WORKFLOW TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    failed = sum(1 for _, result in results if not result)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print()
    print(f"Total: {passed} passed, {failed} failed out of {len(results)} tests")
    print()
    
    if failed == 0:
        print("✓ All workflow tests passed!")
        return 0
    else:
        print(f"✗ {failed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
