import os
import time

import os
import time

def is_binary_file(filepath):
    """Check if a file is binary by looking for null bytes in the first 8KB or by extension."""
    binary_exts = {
        '.zip', '.tar', '.gz', '.rar', '.7z', '.tgz', '.task',
        '.wav', '.mp3', '.ogg', '.flac', '.m4a', '.pcm', '.mp4', '.mov', '.avi', '.mkv',
        '.jar', '.aar', '.apk', '.o', '.a', '.so', '.dll', '.exe', '.class', '.lib', '.obj',
        '.db', '.sqlite', '.db-journal', '.npy', '.npz', '.pkl', '.bin',
        '.png', '.jpg', '.jpeg', '.gif', '.ico', '.webp', '.pdf'
    }
    ext = os.path.splitext(filepath)[1].lower()
    if ext in binary_exts:
        return True
        
    try:
        if not os.path.exists(filepath) or os.path.isdir(filepath):
            return True
        if os.path.getsize(filepath) == 0:
            return False
        with open(filepath, 'rb') as f:
            chunk = f.read(8192)
            if b'\x00' in chunk:
                return True
        return False
    except Exception:
        return True

def get_project_tree(root_dir, exclude_dirs, file_line_map):
    tree_lines = []
    
    def walk_dir(current_dir, prefix=""):
        try:
            items = sorted(os.listdir(current_dir))
        except Exception as e:
            return [f"{prefix}[Error reading {os.path.basename(current_dir)}: {e}]"]
            
        dirs = []
        files = []
        for item in items:
            item_path = os.path.join(current_dir, item)
            if os.path.isdir(item_path):
                if item not in exclude_dirs:
                    dirs.append(item)
            else:
                if item not in ("export_project.py", "project_code_dump.txt", "temp_contents.tmp"):
                    files.append(item)
                    
        filtered_items = dirs + files
        lines = []
        for i, item in enumerate(filtered_items):
            item_path = os.path.join(current_dir, item)
            is_last = (i == len(filtered_items) - 1)
            connector = "└── " if is_last else "├── "
            
            # If it's a file, try to append the line number from the map
            rel_path = os.path.relpath(item_path, root_dir)
            line_suffix = ""
            if not os.path.isdir(item_path) and rel_path in file_line_map:
                line_suffix = f" [Line {file_line_map[rel_path]}]"
                
            lines.append(f"{prefix}{connector}{item}{line_suffix}")
            
            if os.path.isdir(item_path):
                extension_prefix = "    " if is_last else "│   "
                lines.extend(walk_dir(item_path, prefix + extension_prefix))
        return lines

    tree_lines.append(os.path.basename(root_dir.rstrip(os.sep)) or root_dir)
    tree_lines.extend(walk_dir(root_dir))
    return "\n".join(tree_lines)

def export_code(root_dir, output_file, exclude_dirs):
    temp_file = os.path.join(root_dir, "temp_contents.tmp")
    file_line_map = {}
    
    print("Pass 1: Writing file contents to temp file and indexing lines...")
    current_line = 1
    
    with open(temp_file, 'w', encoding='utf-8') as temp_f:
        for dirpath, dirnames, filenames in os.walk(root_dir):
            # Exclude cache/build directories in-place
            dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
            
            for filename in sorted(filenames):
                if filename in ("export_project.py", "project_code_dump.txt", "temp_contents.tmp"):
                    continue
                    
                full_path = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(full_path, root_dir)
                
                # Record the starting line number for this file
                file_line_map[rel_path] = current_line
                
                # Write header
                header = (
                    f"\n\n{'='*80}\n"
                    f"FILE: {rel_path}\n"
                    f"{'='*80}\n\n"
                )
                temp_f.write(header)
                current_line += header.count('\n')
                
                try:
                    if is_binary_file(full_path):
                        # Write binary placeholder
                        size_bytes = os.path.getsize(full_path)
                        content_desc = f"[BINARY / MEDIA / MODEL FILE - Size: {size_bytes:,} bytes]\n"
                        temp_f.write(content_desc)
                        current_line += content_desc.count('\n')
                    else:
                        # Write text file contents incrementally
                        with open(full_path, 'r', encoding='utf-8', errors='replace') as in_f:
                            while True:
                                chunk = in_f.read(65536)
                                if not chunk:
                                    break
                                temp_f.write(chunk)
                                current_line += chunk.count('\n')
                        # Ensure a trailing newline
                        temp_f.write('\n')
                        current_line += 1
                        
                    print(f"Processed: {rel_path}")
                    time.sleep(0.001)  # Throttling to keep system responsive
                except Exception as e:
                    err_msg = f"[Error reading file: {e}]\n"
                    temp_f.write(err_msg)
                    current_line += err_msg.count('\n')
                    print(f"Error processing {rel_path}: {e}")

    # Pass 2: Generate tree and calculate final line offsets
    print("Pass 2: Generating indexed directory tree...")
    # Calculate tree height to shift the file lines accordingly
    # The header of output_file + tree structure + separator takes some lines
    dummy_tree = get_project_tree(root_dir, exclude_dirs, {})
    tree_height = dummy_tree.count('\n') + 1
    
    # Line offset calculation:
    # 1 (Title) + 1 (separator) + tree_height + 2 (newlines) + 2 (contents section header)
    line_offset = 1 + 1 + tree_height + 2 + 2
    
    # Adjust the line map with the offset
    indexed_file_line_map = {path: line + line_offset for path, line in file_line_map.items()}
    
    # Re-generate tree with the correct line references
    tree_str = get_project_tree(root_dir, exclude_dirs, indexed_file_line_map)
    
    # Assemble the final file
    print(f"Assembling final file: {output_file}...")
    with open(output_file, 'w', encoding='utf-8') as out_f:
        out_f.write("PROJECT DIRECTORY STRUCTURE\n")
        out_f.write("===========================\n")
        out_f.write(tree_str)
        out_f.write("\n\n")
        out_f.write("PROJECT CODE AND CONTENTS\n")
        out_f.write("=========================\n")
        
        # Read from temp file and write to final file in chunks
        with open(temp_file, 'r', encoding='utf-8') as temp_f:
            while True:
                chunk = temp_f.read(262144)
                if not chunk:
                    break
                out_f.write(chunk)
                
    # Clean up temp file
    if os.path.exists(temp_file):
        os.remove(temp_file)
        
    print("Export complete!")

if __name__ == "__main__":
    root_path = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(root_path, "project_code_dump.txt")
    
    # Keep standard build/version control exclusions to prevent infinite size
    exclusions_dirs = {
        ".git", ".gradle", ".kotlin", "__pycache__", "build", "dist", 
        "chroma_db", ".idea", "venv", ".venv", "node_modules", ".cxx",
        "bin", "obj", ".settings"
    }
    
    export_code(root_path, output_path, exclusions_dirs)
