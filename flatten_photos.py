#!/usr/bin/env python3
"""
Flatten Photos - Recursively copy all images/videos from nested folders into a single directory.
Handles filename collisions by appending a timestamp + counter.
"""

import os
import shutil
import argparse
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# Common image and video extensions
IMAGE_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp',
    '.heic', '.heif', '.raw', '.cr2', '.cr3', '.nef', '.arw', '.dng',
    '.orf', '.rw2', '.pef', '.srw', '.raf'
}

VIDEO_EXTENSIONS = {
    '.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm', '.m4v',
    '.mpg', '.mpeg', '.3gp', '.mts', '.m2ts', '.vob'
}

ALL_MEDIA_EXTENSIONS = IMAGE_EXTENSIONS | VIDEO_EXTENSIONS


def file_matches_existing(source_file: Path, dest_file: Path) -> bool:
    """Check if source file matches existing destination file (by size)."""
    if not dest_file.exists():
        return False
    try:
        return source_file.stat().st_size == dest_file.stat().st_size
    except OSError:
        return False


def get_unique_filename(dest_dir: Path, original_name: str, collision_counts: dict) -> str:
    """Generate a unique filename if collision exists."""
    stem = Path(original_name).stem
    suffix = Path(original_name).suffix.lower()
    
    dest_path = dest_dir / original_name
    
    if not dest_path.exists() and original_name not in collision_counts:
        return original_name
    
    # Collision detected - append timestamp and counter
    collision_counts[original_name] += 1
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    counter = collision_counts[original_name]
    
    new_name = f"{stem}_{timestamp}_{counter:04d}{suffix}"
    return new_name


def flatten_photos(source_dir: str, dest_dir: str, dry_run: bool = False, 
                   include_all: bool = False, show_progress: bool = True,
                   verbose: bool = False, skip_existing: bool = False):
    """
    Recursively find all media files and copy them to a single destination folder.
    
    Args:
        source_dir: Root directory to search
        dest_dir: Destination folder for all files
        dry_run: If True, only print what would be done
        include_all: If True, copy ALL files regardless of extension
        show_progress: Print progress information for copied files
        verbose: Also print skipped files (hidden files, system files, etc.)
        skip_existing: Skip files that already exist in destination (by name+size)
    """
    source_path = Path(source_dir).resolve()
    dest_path = Path(dest_dir).resolve()
    beats_me_path = dest_path / "beats_me"
    
    if not source_path.exists():
        print(f"Error: Source directory '{source_dir}' does not exist")
        return
    
    # SAFETY: Check if destination is inside source (would cause infinite recursion!)
    try:
        dest_path.relative_to(source_path)
        print(f"ERROR: Destination '{dest_path}' is inside source '{source_path}'!")
        print("This would cause infinite recursion. Please choose a destination outside the source folder.")
        return
    except ValueError:
        pass  # Good - destination is not inside source
    
    if not dry_run:
        dest_path.mkdir(parents=True, exist_ok=True)
        beats_me_path.mkdir(parents=True, exist_ok=True)
    
    # Separate collision tracking for main folder and beats_me
    collision_counts = defaultdict(int)
    beats_me_collision_counts = defaultdict(int)
    
    files_found = 0
    files_copied = 0
    files_unknown = 0
    files_skipped = 0
    files_skipped_existing = 0
    files_processed = 0  # Total files looked at (for progress)
    errors = []
    unknown_extensions = defaultdict(int)
    
    print(f"Source: {source_path}")
    print(f"Destination: {dest_path}")
    print(f"Unknown files: {beats_me_path}")
    print(f"Mode: {'DRY RUN' if dry_run else 'COPY'}")
    print(f"File types: {'ALL FILES' if include_all else 'Images & Videos only'}")
    print("-" * 60)
    
    for root, dirs, files in os.walk(source_path, followlinks=False):  # Don't follow symlinks!
        # Skip hidden directories
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        
        # SAFETY: Skip the destination directory if we somehow encounter it
        current_path = Path(root).resolve()
        try:
            current_path.relative_to(dest_path)
            if verbose:
                print(f"[SKIP]   {current_path} (destination folder, skipping)")
            dirs[:] = []  # Don't descend into this
            continue
        except ValueError:
            pass  # Good - not the destination
        
        for filename in files:
            # Skip hidden files
            if filename.startswith('.'):
                files_skipped += 1
                if verbose:
                    rel_path = (Path(root) / filename).relative_to(source_path)
                    print(f"[SKIP]   {rel_path} (hidden file)")
                continue
            
            # Skip common system/junk files
            if filename.lower() in ('thumbs.db', 'desktop.ini', '.ds_store'):
                files_skipped += 1
                if verbose:
                    rel_path = (Path(root) / filename).relative_to(source_path)
                    print(f"[SKIP]   {rel_path} (system file)")
                continue
                
            file_path = Path(root) / filename
            ext = file_path.suffix.lower()
            rel_source = file_path.relative_to(source_path)
            
            # Progress indicator every 1000 files (when quiet mode)
            files_processed += 1
            if not show_progress and files_processed % 1000 == 0:
                print(f"[PROGRESS] Processed {files_processed} files... (currently in: {Path(root).name})")
            
            # Determine where this file should go
            if include_all or ext in ALL_MEDIA_EXTENSIONS:
                # Known media file -> main destination
                files_found += 1
                target_dir = dest_path
                collision_tracker = collision_counts
                dest_type = "main"
            elif ext:  # Has an extension but not recognized
                # Unknown file type -> beats_me folder
                files_unknown += 1
                unknown_extensions[ext] += 1
                target_dir = beats_me_path
                collision_tracker = beats_me_collision_counts
                dest_type = "beats_me"
            else:
                # No extension at all -> beats_me folder
                files_unknown += 1
                unknown_extensions['(no extension)'] += 1
                target_dir = beats_me_path
                collision_tracker = beats_me_collision_counts
                dest_type = "beats_me"
            
            # Check if we should skip this file (resume mode)
            candidate_dest = target_dir / filename
            if skip_existing and file_matches_existing(file_path, candidate_dest):
                files_skipped_existing += 1
                if verbose:
                    print(f"[EXISTS] {rel_source} (skipped - already in destination)")
                continue
            
            # Get unique destination filename (handles collisions)
            new_filename = get_unique_filename(target_dir, filename, collision_tracker)
            dest_file = target_dir / new_filename
            
            # Log the action
            if show_progress or verbose:
                if dest_type == "beats_me":
                    if new_filename != filename:
                        print(f"[BEATS_ME] {rel_source} -> beats_me/{new_filename}")
                    else:
                        print(f"[BEATS_ME] {rel_source}")
                elif new_filename != filename:
                    print(f"[RENAME] {rel_source} -> {new_filename}")
                else:
                    print(f"[COPY]   {rel_source}")
            
            if not dry_run:
                try:
                    shutil.copy2(file_path, dest_file)  # copy2 preserves metadata
                    files_copied += 1
                except Exception as e:
                    errors.append((file_path, str(e)))
                    print(f"[ERROR]  {file_path}: {e}")
    
    # Summary
    print("-" * 60)
    print(f"Total files processed: {files_processed}")
    print(f"Media files found: {files_found}")
    print(f"Unknown files (-> beats_me): {files_unknown}")
    print(f"Skipped (hidden/system): {files_skipped}")
    if skip_existing:
        print(f"Skipped (already exist): {files_skipped_existing}")
    
    if not dry_run:
        print(f"Files copied: {files_copied}")
        if errors:
            print(f"Errors: {len(errors)}")
    
    collisions = sum(1 for v in collision_counts.values() if v > 0)
    beats_me_collisions = sum(1 for v in beats_me_collision_counts.values() if v > 0)
    if collisions or beats_me_collisions:
        print(f"Filename collisions resolved: {collisions + beats_me_collisions}")
    
    # Show unknown extension breakdown
    if unknown_extensions:
        print(f"\nUnknown file types found:")
        for ext, count in sorted(unknown_extensions.items(), key=lambda x: -x[1]):
            print(f"  {ext}: {count}")
    
    if dry_run:
        print("\nThis was a dry run. No files were copied.")
        print("Remove --dry-run to actually copy files.")


def main():
    parser = argparse.ArgumentParser(
        description="Flatten nested photo/video directories into a single folder",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /mnt/nas/Photos /mnt/nas/AllPhotos --dry-run
  %(prog)s /mnt/nas/Photos /mnt/nas/AllPhotos
  %(prog)s /mnt/nas/Photos /mnt/nas/AllPhotos --skip-existing  # Resume interrupted copy
  %(prog)s /mnt/nas/Photos /mnt/nas/AllPhotos --verbose        # Also show skipped files
  %(prog)s /mnt/nas/Photos /mnt/nas/AllPhotos --all            # ALL files to main folder
        """
    )
    
    parser.add_argument("source", help="Source directory to search recursively")
    parser.add_argument("dest", help="Destination directory for flattened files")
    parser.add_argument("--dry-run", "-n", action="store_true",
                        help="Show what would be done without copying")
    parser.add_argument("--all", "-a", action="store_true", dest="include_all",
                        help="Include ALL files in main folder, not just images/videos")
    parser.add_argument("--quiet", "-q", action="store_true",
                        help="Only show summary, not individual files")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Also show skipped files (hidden, system files, etc.)")
    parser.add_argument("--skip-existing", "-s", action="store_true",
                        help="Skip files already in destination (resume mode, matches by name+size)")
    
    args = parser.parse_args()
    
    flatten_photos(
        source_dir=args.source,
        dest_dir=args.dest,
        dry_run=args.dry_run,
        include_all=args.include_all,
        show_progress=not args.quiet,
        verbose=args.verbose,
        skip_existing=args.skip_existing
    )


if __name__ == "__main__":
    main()
