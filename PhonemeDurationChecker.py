import os
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from collections import defaultdict

def analyze_phoneme_durations(directory):
    phoneme_data = defaultdict(list)
    
    # Walk through all directories and subdirectories
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith('.lab'):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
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
                                
                                # Calculate duration in seconds
                                # Based on your 17-second file with 175M timestamp,
                                # it seems timestamps are in 100-nanosecond units
                                duration = (end - start) / 10000000.0  # Convert to seconds
                                
                                # Store duration for this phoneme
                                phoneme_data[phoneme].append(duration)
                            except ValueError:
                                # Skip lines that don't have valid timestamps
                                continue
                except Exception as e:
                    print(f"Error reading file {filepath}: {e}")
    
    return phoneme_data

def calculate_statistics(phoneme_data):
    results = []
    for phoneme, durations in phoneme_data.items():
        if durations:  # Only process phonemes with valid durations
            total = sum(durations)
            min_dur = min(durations)
            max_dur = max(durations)
            avg_dur = total / len(durations)
            count = len(durations)
            
            results.append({
                'phoneme': phoneme,
                'total': total,
                'min': min_dur,
                'max': max_dur,
                'average': avg_dur,
                'count': count
            })
    
    # Sort by phoneme for consistency
    return sorted(results, key=lambda x: x['phoneme'])

def browse_directory():
    directory = filedialog.askdirectory(title="Select Directory with .lab Files")
    if directory:
        directory_var.set(directory)

def analyze_files():
    directory = directory_var.get()
    if not directory or not os.path.isdir(directory):
        messagebox.showerror("Error", "Please select a valid directory")
        return
    
    # Clear previous results
    for row in tree.get_children():
        tree.delete(row)
    
    # Show loading state
    progress_bar.start(10)
    status_var.set("Analyzing files...")
    root.update()
    
    try:
        # Analyze phoneme durations
        phoneme_data = analyze_phoneme_durations(directory)
        results = calculate_statistics(phoneme_data)
        
        # Display results
        for result in results:
            tree.insert("", "end", values=(
                result['phoneme'],
                f"{result['count']}",
                f"{result['min']:.6f}",
                f"{result['max']:.6f}",
                f"{result['average']:.6f}",
                f"{result['total']:.6f}"
            ))
        
        status_var.set(f"Analysis complete. Found {len(results)} unique phonemes.")
        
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
            f.write("Phoneme,Count,Min Duration (s),Max Duration (s),Average Duration (s),Total Duration (s)\n")
            
            # Write data
            for row in tree.get_children():
                values = tree.item(row)['values']
                f.write(','.join(values) + '\n')
        
        messagebox.showinfo("Success", f"Results exported to {file_path}")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to export results: {str(e)}")

# Create the main window
root = tk.Tk()
root.title("Phoneme Duration Analyzer")
root.geometry("900x600")

# Create variables
directory_var = tk.StringVar()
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
ttk.Button(frame_top, text="Analyze", command=analyze_files).grid(row=0, column=3, padx=(0, 5))
ttk.Button(frame_top, text="Export Results", command=export_results).grid(row=0, column=4)

# Progress bar
progress_bar = ttk.Progressbar(frame_top, mode='indeterminate')
progress_bar.grid(row=1, column=0, columnspan=5, sticky=(tk.W, tk.E), pady=(10, 0))

# Results treeview
columns = ("phoneme", "count", "min", "max", "average", "total")
tree = ttk.Treeview(frame_middle, columns=columns, show="headings")

tree.heading("phoneme", text="Phoneme")
tree.heading("count", text="Count")
tree.heading("min", text="Min Duration (s)")
tree.heading("max", text="Max Duration (s)")
tree.heading("average", text="Average Duration (s)")
tree.heading("total", text="Total Duration (s)")

tree.column("phoneme", width=100)
tree.column("count", width=80)
tree.column("min", width=120)
tree.column("max", width=120)
tree.column("average", width=140)
tree.column("total", width=140)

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