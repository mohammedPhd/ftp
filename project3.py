import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog
from pymongo import MongoClient
from bson.objectid import ObjectId
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import csv

# MongoDB Connection
try:
    client = MongoClient('mongodb://localhost:27017/')
    db = client['expense_manager_db']
    expenses_collection = db['expenses']
    print("Connected to MongoDB successfully!")
except Exception as e:
    print(f"MongoDB connection error: {e}")
    expenses_collection = None

root = tk.Tk()
root.title("Personal Expense Manager")
root.geometry("1000x700")

# Variables
desc_var = tk.StringVar()
amount_var = tk.StringVar()
category_var = tk.StringVar()
date_var = tk.StringVar(value=datetime.today().strftime("%Y-%m-%d"))
total_amount = tk.DoubleVar(value=0.0)
search_date_var = tk.StringVar()

# Categories list
categories = ["Food", "Transport", "Housing", "Bills", "Clothing", 
              "Health", "Education", "Entertainment", "Travel", "Other"]

# ==================== FUNCTIONS ====================

def calculate_total():
    """Recalculate total from treeview"""
    total = 0.0
    for item in tree.get_children():
        values = tree.item(item)['values']
        total += float(values[1])
    total_amount.set(total)
    update_total_label()

def update_total_label():
    """Update the total label display"""
    total_text.set(f"Total: ${total_amount.get():.2f}")

def add_expense():
    """Add expense to database and treeview"""
    desc = desc_var.get().strip()
    amount_text = amount_var.get().strip()
    cat = category_var.get().strip()
    date = date_var.get().strip()
    
    if not desc or not amount_text or not cat or not date:
        messagebox.showwarning("Warning", "Please fill all fields.")
        return
    
    try:
        amount = float(amount_text)
        if amount <= 0:
            raise ValueError("Amount must be positive")
    except ValueError as e:
        messagebox.showerror("Error", "Invalid amount. Please enter a positive number.")
        return
    
    # Save to MongoDB
    if expenses_collection is not None:
        try:
            expense_doc = {
                "description": desc,
                "amount": amount,
                "category": cat,
                "date": date,
                "created_at": datetime.now()
            }
            result = expenses_collection.insert_one(expense_doc)
            
            # Add to treeview with MongoDB ID
            tree.insert("", "end", values=(str(result.inserted_id), desc, f"{amount:.2f}", cat, date))
            
            messagebox.showinfo("Success", "Expense added successfully!")
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to save to database: {str(e)}")
            return
    else:
        # Add without database (fallback)
        tree.insert("", "end", values=("N/A", desc, f"{amount:.2f}", cat, date))
    
    total_amount.set(total_amount.get() + amount)
    update_total_label()
    
    # Clear fields
    desc_var.set("")
    amount_var.set("")
    category_var.set("")
    date_var.set(datetime.today().strftime("%Y-%m-%d"))

def load_all_expenses():
    """Load all expenses from MongoDB"""
    # Clear treeview
    for item in tree.get_children():
        tree.delete(item)
    
    if expenses_collection is None:
        messagebox.showwarning("Warning", "Database not connected!")
        return
    
    try:
        expenses = expenses_collection.find().sort("date", -1)
        total = 0.0
        
        for expense in expenses:
            tree.insert("", "end", values=(
                str(expense["_id"]),
                expense["description"],
                f"{expense['amount']:.2f}",
                expense["category"],
                expense["date"]
            ))
            total += expense["amount"]
        
        total_amount.set(total)
        update_total_label()
        
        messagebox.showinfo("Success", f"Loaded {expenses_collection.count_documents({})} expenses from database.")
    except Exception as e:
        messagebox.showerror("Database Error", f"Failed to load expenses: {str(e)}")

def search_by_date():
    """Search expenses by specific date"""
    search_date = search_date_var.get().strip()
    
    if not search_date:
        messagebox.showwarning("Warning", "Please enter a date to search.")
        return
    
    # Clear treeview
    for item in tree.get_children():
        tree.delete(item)
    
    if expenses_collection is None:
        messagebox.showwarning("Warning", "Database not connected!")
        return
    
    try:
        expenses = expenses_collection.find({"date": search_date}).sort("date", -1)
        total = 0.0
        count = 0
        
        for expense in expenses:
            tree.insert("", "end", values=(
                str(expense["_id"]),
                expense["description"],
                f"{expense['amount']:.2f}",
                expense["category"],
                expense["date"]
            ))
            total += expense["amount"]
            count += 1
        
        total_amount.set(total)
        update_total_label()
        
        if count == 0:
            messagebox.showinfo("Search Result", "No expenses found for this date.")
        else:
            messagebox.showinfo("Search Result", f"Found {count} expense(s) for {search_date}")
    except Exception as e:
        messagebox.showerror("Database Error", f"Failed to search: {str(e)}")

def delete_selected():
    """Delete selected expense from database and treeview"""
    selected_item = tree.selection()
    
    if not selected_item:
        messagebox.showwarning("Warning", "Please select an expense to delete!")
        return
    
    confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this expense?")
    
    if confirm:
        try:
            item_values = tree.item(selected_item[0])['values']
            expense_id = item_values[0]
            amount = float(item_values[2])
            
            # Delete from MongoDB
            if expenses_collection is not None and expense_id != "N/A":
                expenses_collection.delete_one({"_id": ObjectId(expense_id)})
            
            # Delete from treeview
            tree.delete(selected_item[0])
            
            # Update total
            total_amount.set(total_amount.get() - amount)
            update_total_label()
            
            messagebox.showinfo("Success", "Expense deleted successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete expense: {str(e)}")

def export_to_csv():
    """Export expenses to CSV file"""
    if expenses_collection is None:
        messagebox.showwarning("Warning", "Database not connected!")
        return
    
    try:
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Save Expenses as CSV"
        )
        
        if not file_path:
            return
        
        expenses = expenses_collection.find()
        
        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['Description', 'Amount', 'Category', 'Date']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for expense in expenses:
                writer.writerow({
                    'Description': expense['description'],
                    'Amount': expense['amount'],
                    'Category': expense['category'],
                    'Date': expense['date']
                })
        
        messagebox.showinfo("Success", f"Data exported successfully to:\n{file_path}")
    except Exception as e:
        messagebox.showerror("Export Error", f"Failed to export data: {str(e)}")

def show_chart_by_category():
    """Display pie chart and bar chart of expenses by category"""
    if expenses_collection is None:
        messagebox.showwarning("Warning", "Database not connected!")
        return
    
    try:
        # Aggregate by category
        pipeline = [
            {"$group": {
                "_id": "$category",
                "total": {"$sum": "$amount"}
            }},
            {"$sort": {"total": -1}}
        ]
        
        result = list(expenses_collection.aggregate(pipeline))
        
        if not result:
            messagebox.showinfo("No Data", "No expenses available to display.")
            return
        
        categories_list = [item["_id"] for item in result]
        amounts = [item["total"] for item in result]
        
        # Create chart window
        chart_window = tk.Toplevel(root)
        chart_window.title("Expenses by Category")
        chart_window.geometry("1000x500")
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        
        # Pie chart
        colors = plt.cm.Set3(range(len(categories_list)))
        ax1.pie(amounts, labels=categories_list, autopct='%1.1f%%', startangle=90, colors=colors)
        ax1.set_title("Expenses by Category (Pie Chart)", fontsize=14, fontweight='bold')
        
        # Bar chart
        ax2.bar(categories_list, amounts, color=colors)
        ax2.set_xlabel("Category", fontsize=12, fontweight='bold')
        ax2.set_ylabel("Amount ($)", fontsize=12, fontweight='bold')
        ax2.set_title("Expenses by Category (Bar Chart)", fontsize=14, fontweight='bold')
        ax2.tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        
        canvas = FigureCanvasTkAgg(fig, master=chart_window)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
    except Exception as e:
        messagebox.showerror("Chart Error", f"Failed to generate chart: {str(e)}")

def show_chart_by_date():
    """Display line chart of expenses over time"""
    if expenses_collection is None:
        messagebox.showwarning("Warning", "Database not connected!")
        return
    
    try:
        # Aggregate by date
        pipeline = [
            {"$group": {
                "_id": "$date",
                "total": {"$sum": "$amount"}
            }},
            {"$sort": {"_id": 1}}
        ]
        
        result = list(expenses_collection.aggregate(pipeline))
        
        if not result:
            messagebox.showinfo("No Data", "No expenses available to display.")
            return
        
        dates = [item["_id"] for item in result]
        amounts = [item["total"] for item in result]
        
        # Create chart window
        chart_window = tk.Toplevel(root)
        chart_window.title("Expenses by Date")
        chart_window.geometry("1000x500")
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        ax.plot(dates, amounts, marker='o', linestyle='-', linewidth=2, 
               markersize=8, color='#3498db')
        ax.fill_between(dates, amounts, alpha=0.3, color='#3498db')
        ax.set_xlabel("Date", fontsize=12, fontweight='bold')
        ax.set_ylabel("Amount ($)", fontsize=12, fontweight='bold')
        ax.set_title("Expenses Over Time", fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        ax.tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        
        canvas = FigureCanvasTkAgg(fig, master=chart_window)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
    except Exception as e:
        messagebox.showerror("Chart Error", f"Failed to generate chart: {str(e)}")

# ==================== UI LAYOUT ====================

# Title
title_label = tk.Label(root, text="💰 Personal Expense Manager", 
                       font=("Arial", 18, "bold"), bg="#34495e", fg="white", pady=10)
title_label.pack(fill="x")

# Input Frame
input_frame = tk.LabelFrame(root, text="Add New Expense", font=("Arial", 12, "bold"), padx=10, pady=10)
input_frame.pack(padx=10, pady=10, fill="x")

# Description
tk.Label(input_frame, text="Description:", font=("Arial", 10)).grid(row=0, column=0, sticky="w", pady=5)
tk.Entry(input_frame, textvariable=desc_var, width=40, font=("Arial", 10)).grid(row=0, column=1, pady=5, padx=5)

# Amount
tk.Label(input_frame, text="Amount ($):", font=("Arial", 10)).grid(row=1, column=0, sticky="w", pady=5)
tk.Entry(input_frame, textvariable=amount_var, width=20, font=("Arial", 10)).grid(row=1, column=1, pady=5, padx=5, sticky="w")

# Category
tk.Label(input_frame, text="Category:", font=("Arial", 10)).grid(row=2, column=0, sticky="w", pady=5)
category_combo = ttk.Combobox(input_frame, textvariable=category_var, values=categories, 
                             width=37, state="readonly", font=("Arial", 10))
category_combo.grid(row=2, column=1, pady=5, padx=5)
category_combo.current(0)

# Date
tk.Label(input_frame, text="Date (YYYY-MM-DD):", font=("Arial", 10)).grid(row=3, column=0, sticky="w", pady=5)
tk.Entry(input_frame, textvariable=date_var, width=20, font=("Arial", 10)).grid(row=3, column=1, pady=5, padx=5, sticky="w")

# Buttons Frame
button_frame = tk.Frame(input_frame)
button_frame.grid(row=4, column=0, columnspan=2, pady=10)

tk.Button(button_frame, text="Add Expense", command=add_expense, bg="#27ae60", fg="white", 
         font=("Arial", 10, "bold"), width=15, cursor="hand2").pack(side="left", padx=5)

tk.Button(button_frame, text="Load All", command=load_all_expenses, bg="#3498db", fg="white", 
         font=("Arial", 10, "bold"), width=15, cursor="hand2").pack(side="left", padx=5)

# Search Frame
search_frame = tk.LabelFrame(root, text="Search & Actions", font=("Arial", 12, "bold"), padx=10, pady=10)
search_frame.pack(padx=10, pady=5, fill="x")

tk.Label(search_frame, text="Search by Date:", font=("Arial", 10)).pack(side="left", padx=5)
tk.Entry(search_frame, textvariable=search_date_var, width=15, font=("Arial", 10)).pack(side="left", padx=5)

tk.Button(search_frame, text="Search", command=search_by_date, bg="#9b59b6", fg="white", 
         font=("Arial", 9), width=10, cursor="hand2").pack(side="left", padx=3)

tk.Button(search_frame, text="Delete Selected", command=delete_selected, bg="#e74c3c", fg="white", 
         font=("Arial", 9), width=12, cursor="hand2").pack(side="left", padx=3)

tk.Button(search_frame, text="Export CSV", command=export_to_csv, bg="#16a085", fg="white", 
         font=("Arial", 9), width=12, cursor="hand2").pack(side="left", padx=3)

tk.Button(search_frame, text="Chart by Category", command=show_chart_by_category, bg="#f39c12", fg="white", 
         font=("Arial", 9), width=15, cursor="hand2").pack(side="left", padx=3)

tk.Button(search_frame, text="Chart by Date", command=show_chart_by_date, bg="#d35400", fg="white", 
         font=("Arial", 9), width=12, cursor="hand2").pack(side="left", padx=3)

# Treeview Frame
tree_frame = tk.Frame(root)
tree_frame.pack(padx=10, pady=5, fill="both", expand=True)

# Scrollbars
y_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical")
x_scrollbar = ttk.Scrollbar(tree_frame, orient="horizontal")

# Treeview with ID column (hidden)
tree = ttk.Treeview(tree_frame, columns=("ID", "Description", "Amount", "Category", "Date"), 
                    show="headings", height=12,
                    yscrollcommand=y_scrollbar.set,
                    xscrollcommand=x_scrollbar.set)

y_scrollbar.config(command=tree.yview)
x_scrollbar.config(command=tree.xview)

# Configure columns
tree.heading("ID", text="ID")
tree.heading("Description", text="Description")
tree.heading("Amount", text="Amount ($)")
tree.heading("Category", text="Category")
tree.heading("Date", text="Date")

tree.column("ID", width=0, stretch=False)  # Hidden column
tree.column("Description", width=300)
tree.column("Amount", width=100)
tree.column("Category", width=120)
tree.column("Date", width=120)

# Pack scrollbars and tree
y_scrollbar.pack(side="right", fill="y")
x_scrollbar.pack(side="bottom", fill="x")
tree.pack(fill="both", expand=True)

# Total label
total_text = tk.StringVar(value="Total: $0.00")
total_label = tk.Label(root, textvariable=total_text, font=("Arial", 14, "bold"), 
                       bg="#ecf0f1", fg="#e74c3c", pady=10)
total_label.pack(fill="x")

# Load expenses on startup
if expenses_collection is not None:
    root.after(500, load_all_expenses)

root.mainloop()

# Close MongoDB connection on exit
if client:
    client.close()
