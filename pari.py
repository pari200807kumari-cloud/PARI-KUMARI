import tkinter as tk
from tkinter import ttk, messagebox
from mysql.connector import MySQLConnection
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
# --- MySQL Connection ---
def get_connection():
    return MySQLConnection(
        user="root",
        password="pari",
        database="study",
        host="localhost"
    )
# --- Database Setup ---
def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_sessions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            subject VARCHAR(100) NOT NULL,
            hours FLOAT NOT NULL,
            study_date DATE NOT NULL
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()
# --- Database Functions ---
def add_session(subject, hours):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO study_sessions (subject, hours, study_date) VALUES (%s, %s, %s)",
        (subject, hours, datetime.now().date())
    )
    conn.commit()
    cursor.close()
    conn.close()
def get_all_sessions():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM study_sessions ORDER BY study_date DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows
def get_subject_summary():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT subject, SUM(hours) FROM study_sessions GROUP BY subject")
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data
def get_subject_data(subject):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT study_date, hours FROM study_sessions WHERE subject=%s ORDER BY study_date", (subject,))
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data
# --- GUI Class ---
class StudyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📚 Study Analysis App (MySQL + Timer + Charts)")
        self.root.geometry("750x500")
        self.start_time = None
        self.timer_running = False
        # Subject input
        frame_top = ttk.LabelFrame(root, text="Start Study Session")
        frame_top.pack(fill="x", padx=10, pady=5)
        ttk.Label(frame_top, text="Subject:").grid(row=0, column=0, padx=5, pady=5)
        self.subject_var = tk.StringVar()
        ttk.Entry(frame_top, textvariable=self.subject_var, width=25).grid(row=0, column=1, padx=5, pady=5)
        self.timer_label = ttk.Label(frame_top, text="Timer: 00:00:00", font=("Arial", 12))
        self.timer_label.grid(row=0, column=2, padx=10, pady=5)
        ttk.Button(frame_top, text="Start Timer", command=self.start_timer).grid(row=0, column=3, padx=5)
        ttk.Button(frame_top, text="Stop & Save", command=self.stop_timer).grid(row=0, column=4, padx=5)
        # Tabs
        self.tab_control = ttk.Notebook(root)
        self.tab_all = ttk.Frame(self.tab_control)
        self.tab_subject = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab_all, text="All Sessions")
        self.tab_control.add(self.tab_subject, text="Subject-wise Data")
        self.tab_control.pack(expand=1, fill="both")
        # --- Tab 1: All Sessions ---
        self.tree = ttk.Treeview(self.tab_all, columns=("id", "subject", "hours", "date"), show="headings")
        for col in ("id", "subject", "hours", "date"):
            self.tree.heading(col, text=col.capitalize())
            self.tree.column(col, width=120)
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)
        ttk.Button(self.tab_all, text="Show Graphical Analysis", command=self.show_graph).pack(pady=5)
        # --- Tab 2: Subject Data ---
        frame_subject = ttk.Frame(self.tab_subject)
        frame_subject.pack(fill="x", padx=10, pady=5)
        ttk.Label(frame_subject, text="Select Subject:").grid(row=0, column=0, padx=5, pady=5)
        self.subject_combo = ttk.Combobox(frame_subject, state="readonly")
        self.subject_combo.grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(frame_subject, text="Load Data", command=self.load_subject_data).grid(row=0, column=2, padx=5)
        self.tree_subject = ttk.Treeview(self.tab_subject, columns=("date", "hours"), show="headings")
        self.tree_subject.heading("date", text="Date")
        self.tree_subject.heading("hours", text="Hours")
        self.tree_subject.pack(fill="both", expand=True, padx=10, pady=10)
        ttk.Button(self.tab_subject, text="Show Subject Chart", command=self.show_subject_chart).pack(pady=5)
        self.load_data()
    # --- Timer Functions ---
    def start_timer(self):
        if self.timer_running:
            messagebox.showinfo("Info", "Timer already running.")
            return
        if not self.subject_var.get().strip():
            messagebox.showwarning("Warning", "Enter subject before starting timer.")
            return
        self.start_time = datetime.now()
        self.timer_running = True
        self.update_timer()
    def update_timer(self):
        if self.timer_running:
            elapsed = datetime.now() - self.start_time
            self.timer_label.config(text=f"Timer: {str(elapsed).split('.')[0]}")
            self.root.after(1000, self.update_timer)
    def stop_timer(self):
        if not self.timer_running:
            messagebox.showinfo("Info", "Timer is not running.")
            return
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds() / 3600  # in hours
        self.timer_running = False
        subject = self.subject_var.get().strip()
        add_session(subject, duration)
        messagebox.showinfo("Saved", f"Session saved!\nSubject: {subject}\nHours: {duration:.2f}")
        self.load_data()
        self.subject_var.set("")
        self.timer_label.config(text="Timer: 00:00:00")
    # --- Data Loading ---
    def load_data(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        rows = get_all_sessions()
        for r in rows:
            self.tree.insert("", "end", values=r)
        subjects = sorted({r[1] for r in rows})
        self.subject_combo["values"] = subjects

    def load_subject_data(self):
        subject = self.subject_combo.get()
        if not subject:
            messagebox.showwarning("Warning", "Select a subject first.")
            return
        for row in self.tree_subject.get_children():
            self.tree_subject.delete(row)
        data = get_subject_data(subject)
        for d in data:
            self.tree_subject.insert("", "end", values=d)
    # --- Charts ---
    def show_graph(self):
        data = get_subject_summary()
        if not data:
            messagebox.showinfo("Info", "No data available.")
            return
        subjects, hours = zip(*data)
        plt.figure(figsize=(8, 5))
        plt.bar(subjects, hours, color='skyblue')
        plt.title("Total Study Hours per Subject")
        plt.xlabel("Subject")
        plt.ylabel("Hours")
        plt.tight_layout()
        plt.show()
    def show_subject_chart(self):
        subject = self.subject_combo.get()
        if not subject:
            messagebox.showwarning("Warning", "Select a subject first.")
            return
        data = get_subject_data(subject)
        if not data:
            messagebox.showinfo("Info", "No data for this subject.")
            return
        dates, hours = zip(*data)
        plt.figure(figsize=(8, 5))
        plt.plot(dates, hours, marker="o", color="green")
        plt.title(f"Study Trend for {subject}")
        plt.xlabel("Date")
        plt.ylabel("Hours")
        plt.tight_layout()
        plt.show()
# --- Run App ---
if __name__ == "__main__":
    try:
        init_db()
    except Exception as e:
        print("Database connection failed:", e)
        exit(1)
    root = tk.Tk()
    app = StudyApp(root)
    root.mainloop()

