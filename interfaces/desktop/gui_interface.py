"""
Simple GUI Interface for Stable Classifier
A desktop GUI application for non-technical users.

Requirements:
    pip install tkinter

Usage:
    python gui_interface.py
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import threading
import sys
import os
import csv
from datetime import datetime

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from classifier import classify
    from utils import validate_address
    from cost_tracker import cost_tracker
except ImportError as e:
    print(f"Import error: {e}")
    print("Please make sure all required files are in the same directory.")
    sys.exit(1)


class StripCenterClassifierGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🏢 Strip Center Classifier")
        self.root.geometry("800x600")
        self.root.configure(bg='#f0f0f0')
        
        # Variables
        self.current_address = tk.StringVar()
        self.results = []
        self.processing = False
        
        # Create GUI
        self.create_widgets()
        
        # Start with welcome message
        self.show_welcome()
    
    def create_widgets(self):
        """Create all GUI widgets."""
        
        # Title
        title_frame = ttk.Frame(self.root, padding="20")
        title_frame.pack(fill='x')
        
        title_label = ttk.Label(
            title_frame, 
            text="🏢 Strip Center Classifier",
            font=('Arial', 18, 'bold')
        )
        title_label.pack()
        
        subtitle_label = ttk.Label(
            title_frame,
            text="Find out if a property address is a strip center",
            font=('Arial', 10)
        )
        subtitle_label.pack()
        
        # Main content area
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill='both', expand=True)
        
        # Address input section
        input_frame = ttk.LabelFrame(main_frame, text="📍 Enter Address", padding="10")
        input_frame.pack(fill='x', pady=(0, 10))
        
        self.address_entry = ttk.Entry(
            input_frame, 
            textvariable=self.current_address,
            font=('Arial', 12),
            width=60
        )
        self.address_entry.pack(fill='x', pady=(0, 10))
        
        # Buttons
        button_frame = ttk.Frame(input_frame)
        button_frame.pack(fill='x')
        
        self.classify_button = ttk.Button(
            button_frame,
            text="🚀 Classify Address",
            command=self.classify_address,
            style='Accent.TButton'
        )
        self.classify_button.pack(side='left', padx=(0, 5))
        
        self.clear_button = ttk.Button(
            button_frame,
            text="🗑️ Clear",
            command=self.clear_address
        )
        self.clear_button.pack(side='left', padx=(0, 5))
        
        self.cost_button = ttk.Button(
            button_frame,
            text="💰 Show Costs",
            command=self.show_costs
        )
        self.cost_button.pack(side='right')
        
        # Progress bar
        self.progress = ttk.Progressbar(
            main_frame,
            mode='indeterminate',
            length=400
        )
        self.progress.pack(fill='x', pady=(0, 10))
        
        # Results area
        results_frame = ttk.LabelFrame(main_frame, text="📊 Results", padding="10")
        results_frame.pack(fill='both', expand=True)
        
        self.results_text = scrolledtext.ScrolledText(
            results_frame,
            height=15,
            width=80,
            font=('Courier', 10)
        )
        self.results_text.pack(fill='both', expand=True)
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(
            main_frame,
            textvariable=self.status_var,
            relief='sunken',
            anchor='w'
        )
        status_bar.pack(fill='x', pady=(10, 0))
        
        # Menu bar
        self.create_menu()
    
    def create_menu(self):
        """Create menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Load CSV", command=self.load_csv)
        file_menu.add_command(label="Save Results", command=self.save_results)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Show Costs", command=self.show_costs)
        tools_menu.add_command(label="Clear History", command=self.clear_history)
        tools_menu.add_command(label="Setup Wizard", command=self.run_setup_wizard)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="How to Use", command=self.show_help)
        help_menu.add_command(label="About", command=self.show_about)
    
    def show_welcome(self):
        """Show welcome message."""
        welcome_text = """
🏢 Welcome to Strip Center Classifier!

This tool helps you determine if a property address is a strip center
(unanchored retail shopping center).

📋 How to use:
1. Enter a property address in the field above
2. Click "Classify Address" to analyze
3. Review the results and confidence score

💡 Tips:
- Use complete addresses with city and state
- The system shows costs before processing
- First 2,800 addresses per day are FREE

🚀 Try an example:
123 Main St, Dallas, TX 75201

Ready to classify your first address!
        """
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(1.0, welcome_text)
    
    def classify_address(self):
        """Classify the current address."""
        address = self.current_address.get().strip()
        
        if not address:
            messagebox.showwarning("No Address", "Please enter an address to classify.")
            return
        
        if self.processing:
            messagebox.showinfo("Processing", "Please wait for the current classification to complete.")
            return
        
        # Start processing in separate thread
        thread = threading.Thread(target=self._classify_worker, args=(address,))
        thread.daemon = True
        thread.start()
    
    def _classify_worker(self, address):
        """Worker thread for classification."""
        self.processing = True
        self.classify_button.config(state='disabled')
        self.progress.start()
        self.status_var.set("Analyzing address...")
        
        try:
            # Validate address
            is_valid, issues = validate_address(address)
            if not is_valid:
                self.results_text.delete(1.0, tk.END)
                self.results_text.insert(1.0, f"⚠️ Address Issues:\n")
                for issue in issues:
                    self.results_text.insert(tk.END, f"• {issue}\n")
                self.results_text.insert(tk.END, f"\nYou can still proceed, but results may be less accurate.\n")
                self.status_var.set("Address validation completed")
                return
            
            # Classify
            result = classify(address)
            
            # Display results
            self.display_results(result, address)
            
        except Exception as e:
            self.results_text.delete(1.0, tk.END)
            self.results_text.insert(1.0, f"❌ Classification failed:\n{e}\n")
            self.status_var.set("Classification failed")
        
        finally:
            self.processing = False
            self.classify_button.config(state='normal')
            self.progress.stop()
            self.status_var.set("Ready")
    
    def display_results(self, result, address):
        """Display classification results."""
        self.results_text.delete(1.0, tk.END)
        
        # Header
        self.results_text.insert(tk.END, f"🔍 Classification Results\n")
        self.results_text.insert(tk.END, f"{'='*50}\n")
        self.results_text.insert(tk.END, f"Address: {address}\n")
        
        # Result
        is_strip_center = result.get("is_strip_center", "UNKNOWN")
        if is_strip_center == "YES":
            self.results_text.insert(tk.END, f"\n🏢 RESULT: STRIP CENTER DETECTED\n")
            self.results_text.insert(tk.END, f"This property appears to be an unanchored strip center.\n")
        elif is_strip_center == "NO":
            self.results_text.insert(tk.END, f"\n🚫 RESULT: NOT A STRIP CENTER\n")
            self.results_text.insert(tk.END, f"This property does not appear to be a strip center.\n")
        else:
            self.results_text.insert(tk.END, f"\n❓ RESULT: UNCERTAIN\n")
            self.results_text.insert(tk.END, f"Could not determine classification.\n")
        
        # Confidence
        confidence = result.get("confidence", 0)
        self.results_text.insert(tk.END, f"\n📊 Confidence Score: {confidence}%\n")
        
        if confidence >= 70:
            self.results_text.insert(tk.END, f"High confidence - reliable result\n")
        elif confidence >= 40:
            self.results_text.insert(tk.END, f"Medium confidence - fairly reliable\n")
        else:
            self.results_text.insert(tk.END, f"Low confidence - results may be uncertain\n")
        
        # Anchored status
        anchored = result.get("anchored", "NO")
        if anchored == "YES":
            self.results_text.insert(tk.END, f"\n⚓ Anchored Center: Has major anchor tenant\n")
        else:
            self.results_text.insert(tk.END, f"\n✅ Unanchored: No major anchor tenants\n")
        
        # Reasoning
        if result.get("reasoning"):
            self.results_text.insert(tk.END, f"\n📋 Analysis Details:\n")
            for reason in result.get("reasoning", []):
                self.results_text.insert(tk.END, f"• {reason}\n")
        
        # Place name
        if result.get("raw", {}).get("place_name"):
            self.results_text.insert(tk.END, f"\n🏪 Place Name: {result['raw']['place_name']}\n")
        
        # Tenant info
        if result.get("raw", {}).get("nearby_places"):
            tenants = result["raw"]["nearby_places"][:5]
            if tenants:
                self.results_text.insert(tk.END, f"\n🏪 Nearby Businesses:\n")
                for tenant in tenants:
                    self.results_text.insert(tk.END, f"• {tenant.get('name', 'Unknown')}\n")
        
        # Add to results history
        result['timestamp'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        result['address'] = address
        self.results.append(result)
        
        self.status_var.set(f"Classification complete - {is_strip_center}")
    
    def clear_address(self):
        """Clear the address field."""
        self.current_address.set("")
        self.status_var.set("Address cleared")
    
    def clear_history(self):
        """Clear results history."""
        self.results_text.delete(1.0, tk.END)
        self.results = []
        self.show_welcome()
        self.status_var.set("History cleared")
    
    def show_costs(self):
        """Show cost information."""
        session_stats = cost_tracker.get_session_summary()
        
        cost_window = tk.Toplevel(self.root)
        cost_window.title("💰 Cost Information")
        cost_window.geometry("400x300")
        
        text = scrolledtext.ScrolledText(cost_window, height=15, width=50)
        text.pack(fill='both', expand=True, padx=10, pady=10)
        
        cost_info = f"""
💰 Session Cost Summary
{'='*40}

Total Classifications: {session_stats['total_calls']}
Free Calls Used: {session_stats['free_calls']}
Paid Calls: {session_stats['paid_calls']}
Today's Cost: ${session_stats['total_cost']:.3f}

💡 Cost Tips:
- First 2,800 addresses/day are FREE
- Typical cost: ~$0.086 per address
- Use cost manager for detailed tracking

📊 For detailed analysis, run:
python cost_manager.py --summary
        """
        
        text.insert(1.0, cost_info)
        text.config(state='disabled')
    
    def load_csv(self):
        """Load CSV file for batch processing."""
        filename = filedialog.askopenfilename(
            title="Select CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'r') as file:
                    reader = csv.DictReader(file)
                    addresses = [row['address'] for row in reader if 'address' in row]
                
                if addresses:
                    messagebox.showinfo(
                        "CSV Loaded", 
                        f"Found {len(addresses)} addresses in the file.\n\n"
                        "For batch processing, use the command-line version:\n"
                        "python classifier.py --batch"
                    )
                else:
                    messagebox.showwarning("No Addresses", "No addresses found in the CSV file.")
            
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load CSV: {e}")
    
    def save_results(self):
        """Save results to file."""
        if not self.results:
            messagebox.showwarning("No Results", "No results to save.")
            return
        
        filename = filedialog.asksaveasfilename(
            title="Save Results",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'w') as file:
                    file.write("Strip Center Classification Results\n")
                    file.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                    file.write("="*50 + "\n\n")
                    
                    for result in self.results:
                        file.write(f"Address: {result['address']}\n")
                        file.write(f"Result: {result.get('is_strip_center', 'UNKNOWN')}\n")
                        file.write(f"Confidence: {result.get('confidence', 0)}%\n")
                        file.write(f"Timestamp: {result.get('timestamp', 'N/A')}\n")
                        file.write("-" * 30 + "\n")
                
                messagebox.showinfo("Saved", f"Results saved to {filename}")
            
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save results: {e}")
    
    def run_setup_wizard(self):
        """Run setup wizard."""
        messagebox.showinfo(
            "Setup Wizard",
            "To run the setup wizard, use the command line:\n\npython setup_wizard.py"
        )
    
    def show_help(self):
        """Show help information."""
        help_window = tk.Toplevel(self.root)
        help_window.title("Help")
        help_window.geometry("500x400")
        
        text = scrolledtext.ScrolledText(help_window, height=20, width=60)
        text.pack(fill='both', expand=True, padx=10, pady=10)
        
        help_text = """
🏢 Strip Center Classifier - Help

HOW TO USE:
1. Enter a complete property address
2. Click "Classify Address"
3. Review the results

ADDRESS FORMAT:
Use complete addresses with city and state:
• 123 Main St, Dallas, TX 75201
• 456 Oak Ave, Chicago, IL 60601

RESULTS:
- 🏢 Strip Center: Unanchored retail center
- 🚫 Not Strip Center: Other property type
- Confidence Score: 0-100% (higher = more reliable)

COSTS:
- First 2,800 addresses/day are FREE
- Typical cost: ~$0.086 per address
- Click "Show Costs" for current usage

TROUBLESHOOTING:
• Use complete addresses for best results
• Check internet connection for API calls
• Ensure API key is configured

FOR MORE HELP:
• Run: python setup_wizard.py
• Check: README.md file
        """
        
        text.insert(1.0, help_text)
        text.config(state='disabled')
    
    def show_about(self):
        """Show about information."""
        messagebox.showinfo(
            "About",
            "🏢 Strip Center Classifier v1.0\n\n"
            "A sophisticated real estate analysis tool for\n"
            "identifying strip centers from property addresses.\n\n"
            "Features:\n"
            "• Real-time classification\n"
            "• Confidence scoring\n"
            "• Cost tracking\n"
            "• Detailed analysis\n\n"
            "Created for real estate professionals\n"
            "and property researchers."
        )


def main():
    root = tk.Tk()
    app = StripCenterClassifierGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
