import os
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from collections import defaultdict

def analyze_segments(directory, threshold=30):
    results = []
    
    # Walk through all directories and subdirectories
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith('.lab'):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        events = []
                        for line in f:
                            line = line.strip()
                            # Skip empty lines and metadata lines
                            if not line or line.startswith('[') or line.startswith('[file'):
                                continue
                            
                            parts = line.split()
                            if len(parts) < 3:
                                continue
                            
                            try:
                                start = int(parts[0])
                                end = int(parts[1])
                                phoneme = parts[2]
                                
                                # Calculate timestamps in seconds
                                start_sec = start / 10000000.0  # Convert to seconds
                                end_sec = end / 10000000.0  # Convert to seconds
                                
                                events.append((start_sec, end_sec, phoneme))
                            except ValueError:
                                # Skip lines that don't have valid timestamps
                                continue
                        
                        # If we have events, find the segments between break phonemes
                        if events:
                            # Get the total duration of the file
                            total_duration = events[-1][1]
                            
                            # Find all break points (start of break phonemes)
                            break_points = [0.0]  # Start with beginning of file
                            for start, end, phoneme in events:
                                if phoneme in ['SP', 'pau', 'sil']:
                                    break_points.append(start)
                            
                            # Add the end of the last event as final break point
                            break_points.append(total_duration)
                            
                            # Calculate segment durations between break points
                            for i in range(len(break_points) - 1):
                                segment_start = break_points[i]
                                segment_end = break_points[i + 1]
                                segment_duration = segment_end - segment_start
                                
                                if segment_duration > threshold:
                                    results.append({
                                        'file': file,
                                        'file_path': filepath,
                                        'start': segment_start,
                                        'end': segment_end,
                                        'duration': segment_duration
                                    })
                
                except Exception as e:
                    print(f"Error reading file {filepath}: {e}")
    
    return results

def browse_directory():
    directory = filedialog.askdirectory(title="Select Directory with .lab Files")
    if directory:
        directory_var.set(directory)

def analyze_files():
    directory = directory_var.get()
    if not directory or not os.path.isdir(directory):
        messagebox.showerror("Error", "Please select a valid directory")
        return
    
    # Get threshold value
    try:
        threshold = float(threshold_var.get())
    except ValueError:
        messagebox.showerror("Error", "Please enter a valid number for the threshold")
        return
    
    # Clear previous results
    for row in tree.get_children():
        tree.delete(row)
    
    # Show loading state
    progress_bar.start(10)
    status_var.set("Analyzing files...")
    root.update()
    
    try:
        # Analyze segments
        results = analyze_segments(directory, threshold)
        
        # Display results
        for result in results:
            tree.insert("", "end", values=(
                result['file'],
                f"{result['start']:.2f}",
                f"{result['end']:.2f}",
                f"{result['duration']:.2f}",
                result['file_path']
            ))
        
        if results:
            status_var.set(f"Found {len(results)} segments longer than {threshold} seconds.")
        else:
            status_var.set(f"No segments longer than {threshold} seconds found.")
        
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred during analysis: {str(e)}")
        status_var.set("Error occurred during analysis.")
    finally:
        progress_bar.stop()

def export_results():
    if not tree.get_children():
        messagebox.showwarning("Warning", "No data to export. Please analyze files first.")
        return
    
    file_path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
    )
    
    if not file_path:
        return
    
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            # Write header
            f.write("File,Start Time (s),End Time (s),Duration (s),File Path\n")
            
            # Write data
            for row in tree.get_children():
                values = tree.item(row)['values']
                f.write(','.join(values) + '\n')
        
        messagebox.showinfo("Success", f"Results exported to {file_path}")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to export results: {str(e)}")

# Create the main window
root = tk.Tk()
root.title("Segment Duration Analyzer")
root.geometry("1000x600")

# Create variables
directory_var = tk.StringVar()
threshold_var = tk.StringVar(value="30")
status_var = tk.StringVar(value="Select a directory and click Analyze")

# Create frames
frame_top = ttk.Frame(root, padding="10")
frame_top.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

frame_middle = ttk.Frame(root, padding="10")
frame_middle.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

frame_bottom = ttk.Frame(root, padding="10")
frame_bottom.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

# Configure grid weights
root.columnconfigure(0, weight=1)
root.rowconfigure(1, weight=1)

# Directory selection
ttk.Label(frame_top, text="Directory:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
ttk.Entry(frame_top, textvariable=directory_var, width=50).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 5))
ttk.Button(frame_top, text="Browse", command=browse_directory).grid(row=0, column=2, padx=(0, 5))

# Threshold setting
ttk.Label(frame_top, text="Threshold (s):").grid(row=0, column=3, sticky=tk.W, padx=(20, 5))
ttk.Entry(frame_top, textvariable=threshold_var, width=10).grid(row=0, column=4, sticky=(tk.W, tk.E), padx=(0, 5))

# Buttons
ttk.Button(frame_top, text="Analyze", command=analyze_files).grid(row=0, column=5, padx=(0, 5))
ttk.Button(frame_top, text="Export Results", command=export_results).grid(row=0, column=6)

# Progress bar
progress_bar = ttk.Progressbar(frame_top, mode='indeterminate')
progress_bar.grid(row=1, column=0, columnspan=7, sticky=(tk.W, tk.E), pady=(10, 0))

# Results treeview
columns = ("file", "start", "end", "duration", "path")
tree = ttk.Treeview(frame_middle, columns=columns, show="headings")

tree.heading("file", text="File")
tree.heading("start", text="Start Time (s)")
tree.heading("end", text="End Time (s)")
tree.heading("duration", text="Duration (s)")
tree.heading("path", text="File Path")

tree.column("file", width=120)
tree.column("start", width=100)
tree.column("end", width=100)
tree.column("duration", width=100)
tree.column("path", width=400)

# Add scrollbar to treeview
scrollbar = ttk.Scrollbar(frame_middle, orient=tk.VERTICAL, command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)

tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

# Status bar
ttk.Label(frame_bottom, textvariable=status_var).grid(row=0, column=0, sticky=tk.W)

# Configure frame weights
frame_middle.columnconfigure(0, weight=1)
frame_middle.rowconfigure(0, weight=1)

# Start the GUI
root.mainloop()