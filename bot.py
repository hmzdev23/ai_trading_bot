import tkinter as tk
from tkinter import ttk, messagebox
import json
import time
import threading
import random
import alpaca_trade_api as tradeapi
from azure.ai.inference import ChatCompletionsClient
from azure.ai.inference.models import SystemMessage, UserMessage
from azure.core.credentials import AzureKeyCredential
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

endpoint = os.environ.get("AZURE_ENDPOINT", "https://models.github.ai/inference")
DATA_FILE = "equities.json"
# Remove hardcoded secrets, use environment variables instead
key = os.environ.get("ALPACA_KEY")
secret_key = os.environ.get("ALPACA_SECRET")
BASE_URL = os.environ.get("ALPACA_BASE_URL", "https://paper-api.alpaca.markets/")
api = tradeapi.REST(key, secret_key, BASE_URL, api_version='v2')

# Modern UI improvements
class ModernStyle:
    @staticmethod
    def apply(root):
        style = ttk.Style(root)
        # Use 'clam' theme for a modern look
        style.theme_use('clam')
        style.configure('TButton', font=('Segoe UI', 11), padding=6)
        style.configure('TLabel', font=('Segoe UI', 11))
        style.configure('TEntry', font=('Segoe UI', 11))
        style.configure('Treeview', font=('Segoe UI', 10), rowheight=28)
        style.configure('Treeview.Heading', font=('Segoe UI', 11, 'bold'))
        style.map('TButton', background=[('active', '#e1e1e1')])
        style.configure('On.Treeview', background='#d1ffd1')
        style.configure('Off.Treeview', background='#ffd1d1')
        root.option_add("*Font", ("Segoe UI", 11))

def fetch_portfolio():
    positions = api.list_positions()
    portfolio = []
    for position in positions:
        portfolio.append({
            "symbol": position.symbol,
            "qty": position.qty,
            "entry_price": position.avg_entry_price,
            "current_price": position.current_price,
            "unrealized_pl": position.unrealized_pl,
            "side": "buy"
        })
    return portfolio

def fetch_open_orders():
    orders = api.list_orders(status="open")
    open_orders = []
    for order in orders:
        open_orders.append({
            "symbol": order.symbol,
            "qty": order.qty,
            "limit_price": order.limit_price,
            "side": "buy",
        })
    return open_orders

def fetch_mock_api(symbol):
    return{
        "price": 100
    }

def chatgpt_response(message):
    token = os.environ.get("GITHUB_PAT")
    if not token:
        raise RuntimeError("Required environment variable 'GITHUB_PAT' is not set. Please set it before running this code.")
    client = ChatCompletionsClient(endpoint, AzureKeyCredential(token))
    portfolio_data = fetch_portfolio()
    open_orders = fetch_open_orders()

    pre_prompt = f"""
    You are an AI Portfolio Manage responsible for analyzing my portfolio.
    Your tasks are the following:
    1.) Evaluate risk exposures of my current holdings
    2.) Analyze my open limit orders and their potential impact
    3.) provide insights into portfolio health, diversification, trade adj. etc.
    4.) Speculate on the market outlook based on current market conditions
    5.) Identify potential market risks and suggest risk management strategies

    Make sure to format it so that it is terminal friendly, just use text only

    Here is my portfolio: {portfolio_data}

    Here are my open orders {open_orders}

    Overall, answer the following question with priority having that background: {message}
    """

    response = client.complete(
        model = "openai/gpt-5-chat",
        messages=[{"role": "system", "content": pre_prompt}, {"role": "user", "content": message}],
    )
    return response['choices'][0]['message']['content']

class TradingBotGUI:
    def __init__(self, root):
        ModernStyle.apply(root)
        self.root = root
        self.root.title("AI Trading Bot")
        self.root.minsize(800, 600)
        self.center_window(900, 700)
        self.equities = self.load_equities()
        self.system_running = False

        # --- Form Section ---
        self.form_frame = ttk.LabelFrame(root, text="Add New Equity", padding=(15, 10))
        self.form_frame.pack(pady=15, padx=15, fill='x')

        ttk.Label(self.form_frame, text="Symbol:").grid(row=0, column=0, sticky='e', padx=5, pady=5)
        self.symbol_entry = ttk.Entry(self.form_frame, width=10)
        self.symbol_entry.grid(row=0, column=1, sticky='w', padx=5, pady=5)
        self.symbol_entry.focus_set()  # Focus on symbol entry at startup

        ttk.Label(self.form_frame, text="Levels:").grid(row=0, column=2, sticky='e', padx=5, pady=5)
        self.levels_entry = ttk.Entry(self.form_frame, width=5)
        self.levels_entry.grid(row=0, column=3, sticky='w', padx=5, pady=5)

        ttk.Label(self.form_frame, text="Drawdown%:").grid(row=0, column=4, sticky='e', padx=5, pady=5)
        self.drawdown_entry = ttk.Entry(self.form_frame, width=7)
        self.drawdown_entry.grid(row=0, column=5, sticky='w', padx=5, pady=5)

        self.add_button = ttk.Button(self.form_frame, text="Add Equity", command=self.add_equity)
        self.add_button.grid(row=0, column=6, padx=10, pady=5)

        # --- Table Section ---
        self.table_frame = ttk.LabelFrame(root, text="Tracked Equities", padding=(10, 10))
        self.table_frame.pack(pady=10, padx=15, fill='both', expand=True)

        self.tree = ttk.Treeview(self.table_frame, columns=("Symbol", "Position", "Entry Price", "levels", "Status"), show="headings", selectmode='browse')
        for col in ["Symbol", "Position", "Entry Price", "levels", "Status"]:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor='center')
        self.tree.pack(fill='both', expand=True, pady=5)

        # --- Control Buttons ---
        self.button_frame = ttk.Frame(root)
        self.button_frame.pack(pady=5)
        self.toggle_system_button = ttk.Button(self.button_frame, text="Toggle Selected System", command=self.toggle_selected_system)
        self.toggle_system_button.grid(row=0, column=0, padx=10)
        self.remove_button = ttk.Button(self.button_frame, text="Remove Selected Equity", command=self.remove_selected_equity)
        self.remove_button.grid(row=0, column=1, padx=10)

        # --- Chat Section ---
        self.chat_frame = ttk.LabelFrame(root, text="AI Portfolio Chat", padding=(10, 10))
        self.chat_frame.pack(pady=15, padx=15, fill='both', expand=True)
        self.chat_input = ttk.Entry(self.chat_frame, width=80, font=('Segoe UI', 13))
        self.chat_input.grid(row=0, column=0, padx=5, pady=8, sticky='ew')
        self.send_button = ttk.Button(self.chat_frame, text="Send", command=self.send_message)
        self.send_button.grid(row=0, column=1, padx=5, pady=8)
        self.chat_frame.columnconfigure(0, weight=1)
        self.chat_output = tk.Text(
            self.chat_frame,
            height=16,
            width=100,
            state=tk.DISABLED,
            font=('Segoe UI', 13, 'bold'),
            bg='#f7f7fa',
            fg='black',
            wrap='word',
            padx=12,
            pady=10,
            borderwidth=2,
            relief='groove',
            insertbackground='black',
            spacing1=6,
            spacing3=6
        )
        self.chat_output.grid(row=1, column=0, columnspan=2, pady=10, sticky='nsew')
        self.chat_frame.rowconfigure(1, weight=1)

        #load saved data
        self.refresh_table()
        # REMOVE auto-refreshing for now to prevent UI issues
        # self.running = True
        # self.auto_update_thread = threading.Thread(target=self.auto_update, daemon=True)
        # self.auto_update_thread.start()

    def center_window(self, width, height):
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def add_equity(self):
        try:
            print("add_equity called")
            print(f"symbol_entry: '{self.symbol_entry.get()}' levels_entry: '{self.levels_entry.get()}' drawdown_entry: '{self.drawdown_entry.get()}'")
            symbol = self.symbol_entry.get().upper().strip()
            levels = self.levels_entry.get().strip()
            drawdown = self.drawdown_entry.get().strip()
            if not symbol or not levels.isdigit() or not drawdown.replace('.', '', 1).isdigit():
                messagebox.showerror("Error", f"Invalid Input. Symbol: '{symbol}', Levels: '{levels}', Drawdown: '{drawdown}'. Please enter a symbol, integer levels, and numeric drawdown.")
                return
            levels = int(levels)
            drawdown = float(drawdown)/100
            # Use real Alpaca price
            price_data = self.fetch_alpaca_data(symbol)
            entry_price = price_data.get('price', None)
            print(f"entry_price: {entry_price}")
            if entry_price is None or entry_price <= 0:
                messagebox.showerror("Error", f"Could not fetch a valid price for symbol '{symbol}'. Please check the symbol and try again.")
                return
            level_prices = {i+1 : round(entry_price * (1-drawdown*(i+1)), 2) for i in range(levels)}
            print(f"level_prices: {level_prices}")
            self.equities[symbol] = {
                "position": 0,
                "entry_price": entry_price,
                "levels": level_prices,
                "drawdown": drawdown,
                "status": "Off"
            }
            self.save_equities()
            self.refresh_table()
            self.symbol_entry.delete(0, tk.END)
            self.levels_entry.delete(0, tk.END)
            self.drawdown_entry.delete(0, tk.END)
            self.symbol_entry.focus_set()
        except Exception as e:
            print(f"Exception in add_equity: {e}")
            messagebox.showerror("Error", f"Exception in Add Equity: {e}")

    def toggle_selected_system(self):
        try:
            print("toggle_selected_system called")
            selected_items = self.tree.selection()
            if not selected_items:
                messagebox.showwarning("Warning", "No equities selected")
                return
            for item in selected_items:
                values = self.tree.item(item)["values"]
                if not values:
                    continue
                symbol = values[0]
                if symbol in self.equities:
                    self.equities[symbol]["status"] = "On" if self.equities[symbol]["status"] == "Off" else "Off"
            self.save_equities()
            self.refresh_table()
            # Call trade_systems so toggling On will actually send trades to Alpaca
            self.trade_systems()
        except Exception as e:
            print(f"Exception in toggle_selected_system: {e}")
            messagebox.showerror("Error", f"Exception in Toggle: {e}")

    def remove_selected_equity(self):
        try:
            print("remove_selected_equity called")
            selected_items = self.tree.selection()
            if not selected_items:
                messagebox.showwarning("Warning", "No Equity Selected")
                return
            for item in selected_items:
                values = self.tree.item(item)["values"]
                if not values:
                    continue
                symbol = values[0]
                if symbol in self.equities:
                    del self.equities[symbol]
            self.save_equities()
            self.refresh_table()
        except Exception as e:
            print(f"Exception in remove_selected_equity: {e}")
            messagebox.showerror("Error", f"Exception in Remove: {e}")

    def send_message(self):
        try:
            print("send_message called")
            message = self.chat_input.get()
            print(f"chat_input: '{message}'")
            if not message:
                messagebox.showwarning("Warning", "Please enter a message to send.")
                return
            self.chat_output.config(state=tk.NORMAL)
            self.chat_output.insert(tk.END, f"You: {message}\n...waiting for AI response...\n")
            self.chat_output.config(state=tk.DISABLED)
            self.root.update_idletasks()
            response = chatgpt_response(message)
            self.chat_output.config(state=tk.NORMAL)
            self.chat_output.insert(tk.END, f"AI: {response}\n\n")
            self.chat_output.config(state=tk.DISABLED)
            self.chat_input.delete(0, tk.END)
        except Exception as e:
            print(f"Exception in send_message: {e}")
            messagebox.showerror("Error", f"Exception in Send Message: {e}")

    def fetch_alpaca_data(self, symbol):
        try:
            barset = api.get_latest_trade(symbol)
            return {"price": barset.price}
        except Exception as e:
            return {"price": -1}

    def check_existing_orders(self, symbol, price):
        try:
            orders = api.list_orders(status='open', symbols=symbol)
            for order in orders:
                if float(order.limit_price) == price:
                    return True
        except Exception as e:
            messagebox.showerror("API Error", f"Error Checking Orders {e}")
        return False

    def get_max_entry_price(self, symbol):
        try:
            orders = api.list_orders(status="filled", limit=50)
            prices = [float(order.filled_avg_price) for order in orders if
                      order.filled_avg_price and order.symbol == symbol]
            return max(prices) if prices else -1
        except Exception as e:
            messagebox.showerror("API Error", f"Error Fetching Orders {e}")
            return 0

    def trade_systems(self):
        for symbol, data in self.equities.items():
            if data["status"] == "On":
                position_exists = False
                try:
                    position = api.get_position(symbol)
                    entry_price = self.get_max_entry_price(symbol)
                    position_exists = True
                except Exception as e:
                    api.submit_order(
                        symbol = symbol,
                        qty = 1,
                        side = 'buy',
                        type = 'market',
                        time_in_force = 'gtc'
                    )
                    messagebox.showinfo("Order Placed", f"Initial Order Placed For {symbol}")
                    time.sleep(2)
                    entry_price = self.get_max_entry_price(symbol)
                print(entry_price)

                # Check for valid entry price
                if entry_price is None or entry_price <= 0:
                    messagebox.showerror("Order Error", f"Invalid entry price for {symbol}: {entry_price}. Skipping order placement.")
                    continue

                # Only generate levels with positive prices
                max_valid_level = int(1 // data['drawdown'])
                num_levels = min(len(data['levels']), max_valid_level)
                level_prices = {i + 1: round(entry_price * (1 - data['drawdown'] * (i + 1)), 2)
                                for i in range(num_levels)
                                if (1 - data['drawdown'] * (i + 1)) > 0}
                existing_levels = self.equities.get(symbol, {}).get('levels', {})
                for level, price in level_prices.items():
                    if price <= 0:
                        messagebox.showerror("Order Error", f"Invalid limit price for {symbol} at level {level}: {price}. Skipping this level.")
                        continue
                    if level not in existing_levels and -level not in existing_levels:
                        existing_levels[level] = price

                self.equities[symbol]['entry_price'] = entry_price
                self.equities[symbol]['levels'] = existing_levels
                self.equities[symbol]['position'] = 1

                for level, price in level_prices.items():
                    if price > 0 and level in self.equities[symbol]['levels']:
                        self.place_order(symbol, price, level)

            self.save_equities()
            self.refresh_table()
        else:
            return

    def place_order(self, symbol, price, level):
        if price is None or price <= 0:
            messagebox.showerror("Order Error", f"Cannot place order for {symbol} at invalid price: {price}")
            return
        if -level in self.equities[symbol]["levels"] or '-1' in self.equities[symbol]["levels"].keys():
            return

        try:
            api.submit_order(
                symbol=symbol,
                qty=1,
                side='buy',
                type='limit',
                time_in_force='gtc',
                limit_price=price
            )
            self.equities[symbol]["levels"][-level] = price
            del self.equities[symbol]["levels"][level]
            print(f"Place order for {symbol}@{price}")
        except Exception as e:
            messagebox.showerror("Order Error", f"Error Placing Order {e}")

    def refresh_table(self):
        print("refresh_table called")
        # Try to preserve selection
        selected = self.tree.selection()
        selected_symbol = None
        if selected:
            selected_symbol = self.tree.item(selected[0])["values"][0]
        for row in self.tree.get_children():
            self.tree.delete(row)
        for symbol, data in self.equities.items():
            item = self.tree.insert('', 'end', values=(
                symbol,
                data["position"],
                data["entry_price"],
                str(data["levels"]),
                data["status"]
            ))
            # Restore selection if possible
            if selected_symbol and symbol == selected_symbol:
                self.tree.selection_set(item)

    def save_equities(self):
        with open(DATA_FILE, 'w') as f:
            json.dump(self.equities, f)

    def load_equities(self):
        try:
            with open(DATA_FILE, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def on_close(self):
        self.running = False
        self.save_equities()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = TradingBotGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
