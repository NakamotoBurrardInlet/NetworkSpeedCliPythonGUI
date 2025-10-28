import tkinter as tk
from tkinter import ttk, scrolledtext
import psutil
import time
import threading
import subprocess
import platform

# Attempt to import speedtest. If not installed, guide the user.
try:
    import speedtest
    SPEEDTEST_AVAILABLE = True
except ImportError:
    SPEEDTEST_AVAILABLE = False
    print("Warning: 'speedtest-cli' (or 'speedtest') library not found.")
    print("Install with: pip install speedtest-cli")

class NetworkOptimizerGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Ethical Network & System Diagnostics")
        self.geometry("850x650")
        self.is_running = True
        self.download_speed = tk.StringVar(value="0.00 Mbps")
        self.upload_speed = tk.StringVar(value="0.00 Mbps")
        self.cpu_percent = tk.StringVar(value="0%")
        self.ram_percent = tk.StringVar(value="0%")
        
        # Configure modern styling
        style = ttk.Style(self)
        style.configure('TFrame', background='#e0e0e0')
        style.configure('TLabel', background='#e0e0e0', font=('Arial', 10))
        style.configure('H1.TLabel', font=('Arial', 18, 'bold'), foreground='#0056b3')
        style.configure('Gauge.TLabel', font=('Arial', 28, 'bold'), foreground='#333')
        
        self.create_widgets()
        
        # Start monitoring in a separate thread
        self.monitor_thread = threading.Thread(target=self.real_time_monitor, daemon=True)
        self.monitor_thread.start()
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        # --- Header ---
        header_frame = ttk.Frame(self, padding="15", relief='raised')
        header_frame.pack(fill='x')
        ttk.Label(header_frame, text="Network and System Performance Monitor", style='H1.TLabel').pack(pady=5)
        
        # --- Notebook (Tabs) ---
        notebook = ttk.Notebook(self)
        notebook.pack(pady=10, padx=10, expand=True, fill="both")
        
        # --- 1. Real-Time Status Tab ---
        status_frame = ttk.Frame(notebook, padding="10")
        notebook.add(status_frame, text="Real-Time Status")
        self._create_status_widgets(status_frame)
        
        # --- 2. Diagnostics Tab ---
        diag_frame = ttk.Frame(notebook, padding="10")
        notebook.add(diag_frame, text="Diagnostics & Tools")
        self._create_diagnostic_widgets(diag_frame)

        # --- 3. Log Terminal Tab ---
        log_frame = ttk.Frame(notebook, padding="10")
        notebook.add(log_frame, text="Log Terminal")
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, width=100, state='disabled', wrap=tk.WORD, font=('Courier', 10))
        self.log_text.pack(expand=True, fill="both")

    def _create_status_widgets(self, frame):
        # Network Gauges
        net_group = ttk.LabelFrame(frame, text="Network Traffic (Local)", padding="10")
        net_group.pack(fill='x', pady=10)
        
        dl_label = ttk.Label(net_group, text="Download:", font=('Arial', 14))
        dl_label.grid(row=0, column=0, padx=20, pady=10, sticky='w')
        ttk.Label(net_group, textvariable=self.download_speed, style='Gauge.TLabel').grid(row=0, column=1, padx=20, pady=10)
        
        ul_label = ttk.Label(net_group, text="Upload:", font=('Arial', 14))
        ul_label.grid(row=1, column=0, padx=20, pady=10, sticky='w')
        ttk.Label(net_group, textvariable=self.upload_speed, style='Gauge.TLabel').grid(row=1, column=1, padx=20, pady=10)

        # System Resources
        sys_group = ttk.LabelFrame(frame, text="System Resources", padding="10")
        sys_group.pack(fill='x', pady=10)
        
        ttk.Label(sys_group, text="CPU Usage:").grid(row=0, column=0, padx=10, pady=5, sticky='w')
        ttk.Label(sys_group, textvariable=self.cpu_percent, font=('Arial', 14)).grid(row=0, column=1, padx=10, pady=5, sticky='w')
        
        ttk.Label(sys_group, text="RAM Usage:").grid(row=1, column=0, padx=10, pady=5, sticky='w')
        ttk.Label(sys_group, textvariable=self.ram_percent, font=('Arial', 14)).grid(row=1, column=1, padx=10, pady=5, sticky='w')

    def _create_diagnostic_widgets(self, frame):
        # Speed Test Button
        if SPEEDTEST_AVAILABLE:
            ttk.Label(frame, text="Objective Connection Speed Test:").pack(pady=5, padx=10, anchor='w')
            ttk.Button(frame, text="RUN INTERNET SPEED TEST", command=self.run_speed_test_threaded, style='Accent.TButton').pack(pady=10)
        else:
            ttk.Label(frame, text="Speed Test Unavailable. Please install 'speedtest-cli' to enable this feature.", 
                      foreground='red').pack(pady=10)

        # Ping/Latency Tool
        ttk.Label(frame, text="Ping Test (Latency to Google DNS 8.8.8.8):").pack(pady=5, padx=10, anchor='w')
        ttk.Button(frame, text="Run Ping Test", command=lambda: self.run_cli_command_threaded('ping_test'), style='Accent.TButton').pack(pady=10)

        # Route Tracing Tool
        ttk.Label(frame, text="Trace Route (See the path to google.com):").pack(pady=5, padx=10, anchor='w')
        ttk.Button(frame, text="Run Trace Route", command=lambda: self.run_cli_command_threaded('trace_route'), style='Accent.TButton').pack(pady=10)


    def log_message(self, message, error=False):
        """Logs a message to the GUI terminal in a thread-safe manner."""
        self.after(0, self._log_message_safe, message, error)

    def _log_message_safe(self, message, error):
        """Internal function to update the log text widget."""
        tag = 'error' if error else 'normal'
        self.log_text.config(state='normal')
        self.log_text.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {message}\n", tag)
        self.log_text.see(tk.END) # Auto-scroll
        self.log_text.config(state='disabled')
        
    def run_speed_test_threaded(self):
        """Starts the speed test in a new thread to keep the GUI responsive."""
        if not SPEEDTEST_AVAILABLE:
            self.log_message("Error: speedtest-cli not installed.", error=True)
            return
            
        self.log_message("Starting full speed test. This may take a minute...")
        threading.Thread(target=self.execute_speed_test, daemon=True).start()

    def execute_speed_test(self):
        """Executes the speedtest and logs the results."""
        try:
            st = speedtest.Speedtest()
            st.get_best_server()
            
            self.log_message("Finding optimal server...")
            
            # Download Test
            download = st.download()
            self.log_message("Running download test...")
            
            # Upload Test
            upload = st.upload()
            self.log_message("Running upload test...")
            
            # Convert bits/s to Mbps
            download_mbps = (download / 1024 / 1024)
            upload_mbps = (upload / 1024 / 1024)
            ping_ms = st.results.ping
            
            # Log final result
            self.log_message("--- SPEED TEST RESULTS ---")
            self.log_message(f"Ping: {ping_ms:.2f} ms")
            self.log_message(f"Download: {download_mbps:.2f} Mbps")
            self.log_message(f"Upload: {upload_mbps:.2f} Mbps")
            self.log_message("--------------------------")
            
        except Exception as e:
            self.log_message(f"Speed Test Error: {e}", error=True)
            
    def run_cli_command_threaded(self, command_type):
        """Starts a CLI network command in a new thread."""
        threading.Thread(target=self.execute_cli_command, args=(command_type,), daemon=True).start()

    def execute_cli_command(self, command_type):
        """Executes a system-level network command (ping or traceroute)."""
        if command_type == 'ping_test':
            host = "8.8.8.8"
            # Use appropriate ping command for OS
            ping_cmd = ['ping', '-n', '4', host] if platform.system() == "Windows" else ['ping', '-c', '4', host] 
            self.log_message(f"Running command: {' '.join(ping_cmd)}")
            
        elif command_type == 'trace_route':
            host = "google.com"
            # Use appropriate command for OS
            if platform.system() == "Windows":
                trace_cmd = ['tracert', host]
            else:
                trace_cmd = ['traceroute', host]
            self.log_message(f"Running command: {' '.join(trace_cmd)}")
        else:
            return

        try:
            # Run the command and capture output
            process = subprocess.run(
                trace_cmd if command_type == 'trace_route' else ping_cmd, 
                capture_output=True, text=True, timeout=10
            )
            self.log_message(f"--- {command_type.upper().replace('_', ' ')} RESULT ---")
            for line in process.stdout.splitlines():
                 self.log_message(line)
            self.log_message("---------------------------------")
            
        except subprocess.TimeoutExpired:
            self.log_message(f"Error: Command {command_type} timed out.", error=True)
        except FileNotFoundError:
             self.log_message(f"Error: {trace_cmd[0]} or {ping_cmd[0]} command not found. Is it in your system PATH?", error=True)
        except Exception as e:
            self.log_message(f"An error occurred during {command_type}: {e}", error=True)

    def real_time_monitor(self):
        """Monitors system network and resource I/O."""
        last_net_io = psutil.net_io_counters()

        while self.is_running:
            time.sleep(1)
            
            # Network I/O Calculation
            current_net_io = psutil.net_io_counters()
            bytes_recv = current_net_io.bytes_recv - last_net_io.bytes_recv
            bytes_sent = current_net_io.bytes_sent - last_net_io.bytes_sent
            
            # Convert to Mbps
            download_mbps = (bytes_recv * 8) / 1048576 
            upload_mbps = (bytes_sent * 8) / 1048576 
            
            # System Resource Metrics
            cpu_usage = psutil.cpu_percent(interval=None) # Non-blocking call
            ram_usage = psutil.virtual_memory().percent
            
            # Update GUI variables (thread-safe update via self.after)
            self.after(0, self._update_gui_safe, download_mbps, upload_mbps, cpu_usage, ram_usage)

            last_net_io = current_net_io

    def _update_gui_safe(self, dl_mbps, ul_mbps, cpu, ram):
        """Thread-safe update of all GUI variables."""
        self.download_speed.set(f"{dl_mbps:.2f} Mbps")
        self.upload_speed.set(f"{ul_mbps:.2f} Mbps")
        self.cpu_percent.set(f"{cpu:.1f}%")
        self.ram_percent.set(f"{ram:.1f}%")

    def on_closing(self):
        """Handle window closing cleanly."""
        self.log_message("Stopping monitoring threads...")
        self.is_running = False
        # Give threads a moment to stop gracefully (optional)
        time.sleep(0.5) 
        self.destroy()

if __name__ == "__main__":
    app = NetworkOptimizerGUI()
    app.mainloop()