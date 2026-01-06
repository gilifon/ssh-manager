import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
import os
import subprocess
import sys
from pathlib import Path


CONFIG_FILE = Path.home() / ".ssh_manager" / "connections.json"


class SSHManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SSH Manager")
        self.root.geometry("320x400")
        self.root.resizable(False, False)
        self.connections = self.load_connections()
        
        self.setup_ui()
        self.refresh_connections_list()
    
    def setup_ui(self):
        """Setup the GUI layout"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title = ttk.Label(main_frame, text="SSH Connections", font=("Arial", 14, "bold"))
        title.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=10)
        
        # Connections listbox
        list_frame = ttk.Frame(main_frame)
        list_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.connections_listbox = tk.Listbox(list_frame, height=15, yscrollcommand=scrollbar.set)
        self.connections_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.connections_listbox.bind('<Double-Button-1>', lambda e: self.connect())
        scrollbar.config(command=self.connections_listbox.yview)
        
        # Buttons at bottom
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Button(button_frame, text="Connect", command=self.connect).grid(row=0, column=0, sticky=(tk.W, tk.E), padx=2)
        ttk.Button(button_frame, text="New", command=self.add_connection).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=2)
        ttk.Button(button_frame, text="Edit", command=self.edit_connection).grid(row=0, column=2, sticky=(tk.W, tk.E), padx=2)
        ttk.Button(button_frame, text="Delete", command=self.delete_connection).grid(row=0, column=3, sticky=(tk.W, tk.E), padx=2)
        ttk.Button(button_frame, text="Refresh", command=self.refresh_connections_list).grid(row=0, column=4, sticky=(tk.W, tk.E), padx=2)
        
        # Configure grid weights for buttons to expand
        for i in range(5):
            button_frame.columnconfigure(i, weight=1)
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
    
    def load_connections(self):
        """Load connections from config file"""
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r') as f:
                    return json.load(f)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load connections: {e}")
                return {}
        return {}
    
    def save_connections(self):
        """Save connections to config file"""
        try:
            CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(CONFIG_FILE, 'w') as f:
                json.dump(self.connections, f, indent=2)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save connections: {e}")
    
    def refresh_connections_list(self):
        """Refresh the connections listbox"""
        self.connections_listbox.delete(0, tk.END)
        for name in sorted(self.connections.keys()):
            conn = self.connections[name]
            display_text = f"{name} ({conn['user']}@{conn['host']}:{conn['port']})"
            self.connections_listbox.insert(tk.END, display_text)
    
    def get_selected_connection(self):
        """Get the currently selected connection name"""
        selection = self.connections_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a connection")
            return None
        index = selection[0]
        names = sorted(self.connections.keys())
        return names[index]
    
    def add_connection(self):
        """Open dialog to add a new connection"""
        dialog = ConnectionDialog(self.root, "New SSH Connection")
        self.root.wait_window(dialog)
        if dialog.result:
            name = dialog.result['name']
            if name in self.connections:
                messagebox.showerror("Error", "Connection already exists")
                return
            self.connections[name] = {
                'host': dialog.result['host'],
                'port': dialog.result['port'],
                'user': dialog.result['user'],
                'key': dialog.result['key']
            }
            self.save_connections()
            self.refresh_connections_list()
            #messagebox.showinfo("Success", f"Connection '{name}' added")
    
    def edit_connection(self):
        """Edit the selected connection"""
        name = self.get_selected_connection()
        if not name:
            return
        
        conn = self.connections[name]
        dialog = ConnectionDialog(self.root, "Edit SSH Connection", 
                                 name=name, host=conn['host'], 
                                 port=conn['port'], user=conn['user'],
                                 key=conn.get('key', ''))
        self.root.wait_window(dialog)
        if dialog.result:
            del self.connections[name]
            new_name = dialog.result['name']
            self.connections[new_name] = {
                'host': dialog.result['host'],
                'port': dialog.result['port'],
                'user': dialog.result['user'],
                'key': dialog.result['key']
            }
            self.save_connections()
            self.refresh_connections_list()
            #messagebox.showinfo("Success", f"Connection updated")
    
    def delete_connection(self):
        """Delete the selected connection"""
        name = self.get_selected_connection()
        if not name:
            return
        
        if messagebox.askyesno("Confirm", f"Delete connection '{name}'?"):
            del self.connections[name]
            self.save_connections()
            self.refresh_connections_list()
            #messagebox.showinfo("Success", f"Connection deleted")
    
    def connect(self):
        """Open SSH connection in console"""
        name = self.get_selected_connection()
        if not name:
            return
        
        conn = self.connections[name]
        host = conn['host']
        port = conn['port']
        user = conn['user']
        key = conn.get('key', '')
        
        # Build SSH command
        cmd = ['ssh']
        
        if key:
            cmd.extend(['-i', key])
        
        cmd.extend(['-p', str(port)])
        cmd.append(f'{user}@{host}')
        
        # Open in console
        if sys.platform == 'win32':
            # Use subprocess.list2cmdline for proper quoting on Windows
            cmd_str = subprocess.list2cmdline(cmd)
            subprocess.Popen(['cmd', '/k', cmd_str], creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            subprocess.Popen(['gnome-terminal', '--', *cmd], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


class ConnectionDialog(tk.Toplevel):
    def __init__(self, parent, title, name='', host='', port=22, user='', key=''):
        super().__init__(parent)
        self.title(title)
        self.geometry("400x300")
        self.result = None
        self.resizable(False, False)
        
        # Fields
        ttk.Label(self, text="Name:").grid(row=0, column=0, sticky=tk.W, padx=10, pady=5)
        self.name_entry = ttk.Entry(self, width=30)
        self.name_entry.insert(0, name)
        self.name_entry.grid(row=0, column=1, padx=10, pady=5)
        
        ttk.Label(self, text="Host:").grid(row=1, column=0, sticky=tk.W, padx=10, pady=5)
        self.host_entry = ttk.Entry(self, width=30)
        self.host_entry.insert(0, host)
        self.host_entry.grid(row=1, column=1, padx=10, pady=5)
        
        ttk.Label(self, text="Port:").grid(row=2, column=0, sticky=tk.W, padx=10, pady=5)
        self.port_entry = ttk.Entry(self, width=30)
        self.port_entry.insert(0, str(port))
        self.port_entry.grid(row=2, column=1, padx=10, pady=5)
        
        ttk.Label(self, text="User:").grid(row=3, column=0, sticky=tk.W, padx=10, pady=5)
        self.user_entry = ttk.Entry(self, width=30)
        self.user_entry.insert(0, user)
        self.user_entry.grid(row=3, column=1, padx=10, pady=5)
        
        ttk.Label(self, text="Key (optional):").grid(row=4, column=0, sticky=tk.W, padx=10, pady=5)
        self.key_entry = ttk.Entry(self, width=30)
        self.key_entry.insert(0, key)
        self.key_entry.grid(row=4, column=1, padx=10, pady=5)
        
        # Buttons
        button_frame = ttk.Frame(self)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)
        
        ttk.Button(button_frame, text="Save", command=self.save).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.cancel).pack(side=tk.LEFT, padx=5)
        
        self.transient(parent)
        self.grab_set()
    
    def save(self):
        """Validate and save the connection"""
        name = self.name_entry.get().strip()
        host = self.host_entry.get().strip()
        port = self.port_entry.get().strip()
        user = self.user_entry.get().strip()
        key = self.key_entry.get().strip()
        
        if not all([name, host, user]):
            messagebox.showwarning("Warning", "Name, Host, and User are required")
            return
        
        try:
            port = int(port)
        except ValueError:
            messagebox.showerror("Error", "Port must be a number")
            return
        
        self.result = {
            'name': name,
            'host': host,
            'port': port,
            'user': user,
            'key': key
        }
        self.destroy()
    
    def cancel(self):
        """Cancel the dialog"""
        self.destroy()


def main():
    root = tk.Tk()
    app = SSHManagerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
