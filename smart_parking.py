#----Smart Parking Management System-----
import json
import math
import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

DATA_FILE = "parking_data.json"
TIME_FMT = "%Y-%m-%d %H:%M:%S"

VEHICLE_TYPES = {
    "2-Wheeler": {"prefix": "T", "slots": 20, "rate": 10},
    "3-Wheeler": {"prefix": "A", "slots": 10, "rate": 20},
    "4-Wheeler": {"prefix": "C", "slots": 20, "rate": 40},
    "Heavy Vehicle": {"prefix": "H", "slots": 5, "rate": 100},
}

FREE_COLOR = "#4caf50"
BUSY_COLOR = "#e53935"

# ------------- PARKING SYSTEM ----------------

class ParkingSystem:

    def __init__(self):
        self.parked = {}
        self.history = []
        self.load()

    # ---------- FILE HANDLING ----------

    def load(self):
        if not os.path.exists(DATA_FILE):
            self.parked, self.history = {}, []
            return

        try:
            with open(DATA_FILE, "r") as f:
                data = json.load(f)

            # Check whether loaded data is a dictionary
            if isinstance(data, dict):

                parked = data.get("parked", {})
                history = data.get("history", [])

                self.parked = parked if isinstance(parked, dict) else {}
                self.history = history if isinstance(history, list) else []

            # Handle an old or incorrect list format
            elif isinstance(data, list):
                self.parked, self.history = {}, []

            else:
                self.parked, self.history = {}, []

        except (json.JSONDecodeError, OSError):
            self.parked, self.history = {}, []

    def save(self):
        with open(DATA_FILE, "w") as f:
            json.dump({
                "parked": self.parked,
                "history": self.history
            }, f, indent=4)

    # ---------- HELPERS ----------

    @staticmethod
    def clean_number(number):
        return number.strip().upper().replace(" ", "").replace("-", "")

    def slot_ids(self, vtype):
        info = VEHICLE_TYPES[vtype]
        return [
            f"{info['prefix']}{i:02d}"
            for i in range(1, info["slots"] + 1)
        ]

    def free_slot(self, vtype):
        for slot in self.slot_ids(vtype):
            if slot not in self.parked:
                return slot
        return None

    def find_slot(self, number):
        for slot, v in self.parked.items():
            if v["number"] == number:
                return slot
        return None

    def free_count(self, vtype):
        return sum(
            1 for s in self.slot_ids(vtype)
            if s not in self.parked
        )

    @staticmethod
    def calculate_fee(vtype, entry, exit_time):
        seconds = (exit_time - entry).total_seconds()
        hours = max(1, math.ceil(seconds / 3600))
        return hours, hours * VEHICLE_TYPES[vtype]["rate"]

    # ---------- MAIN OPERATIONS ----------

    def park(self, number, owner, vtype):
        number = self.clean_number(number)

        if not number or not number.isalnum():
            raise ValueError(
                "Enter a valid vehicle number (letters and digits only)."
            )

        if vtype not in VEHICLE_TYPES:
            raise ValueError("Please select a vehicle type.")

        if self.find_slot(number):
            raise ValueError(
                f"Vehicle {number} is already parked."
            )

        slot = self.free_slot(vtype)

        if slot is None:
            raise ValueError(
                f"Sorry, no free slots for {vtype}."
            )

        self.parked[slot] = {
            "number": number,
            "owner": owner.strip() or "-",
            "type": vtype,
            "entry": datetime.now().strftime(TIME_FMT),
        }

        self.save()
        return slot

    def exit_vehicle(self, number):
        number = self.clean_number(number)
        slot = self.find_slot(number)

        if slot is None:
            raise ValueError(
                f"Vehicle {number} not found in the parking."
            )

        v = self.parked.pop(slot)

        entry = datetime.strptime(v["entry"], TIME_FMT)
        now = datetime.now()

        hours, fee = self.calculate_fee(
            v["type"], entry, now
        )

        record = {
            "number": v["number"],
            "owner": v["owner"],
            "type": v["type"],
            "slot": slot,
            "entry": v["entry"],
            "exit": now.strftime(TIME_FMT),
            "hours": hours,
            "fee": fee,
        }

        self.history.append(record)
        self.save()

        return record

    def total_revenue(self):
        return sum(r["fee"] for r in self.history)

# ---------- DURATION FORMATTER ----------

def format_duration(entry_str):
    delta = datetime.now() - datetime.strptime(
        entry_str, TIME_FMT
    )

    total_min = int(delta.total_seconds() // 60)

    return f"{total_min // 60}h {total_min % 60}m"

# ---------------- GUI ----------------------

class ParkingApp:

    def __init__(self, root):
        self.root = root
        self.ps = ParkingSystem()

        root.title("Smart Parking Management System")
        root.geometry("920x640")
        root.minsize(880, 600)

        header = tk.Frame(root, bg="#1f3a5f")
        header.pack(fill="x")

        tk.Label(
            header,
            text="SMART PARKING MANAGEMENT SYSTEM",
            font=("Segoe UI", 18, "bold"),
            bg="#1f3a5f",
            fg="white",
            pady=10
        ).pack(side="left", padx=15)

        self.clock_label = tk.Label(
            header,
            font=("Segoe UI", 11),
            bg="#1f3a5f",
            fg="#cfd8dc"
        )
        self.clock_label.pack(side="right", padx=15)

        self.nb = ttk.Notebook(root)
        self.nb.pack(
            fill="both",
            expand=True,
            padx=8,
            pady=8
        )

        self.build_entry_tab()
        self.build_map_tab()
        self.build_parked_tab()
        self.build_history_tab()

        self.refresh_all()
        self.tick()

    # ---------- CLOCK ----------

    def tick(self):
        self.clock_label.config(
            text=datetime.now().strftime(
                "%d %b %Y   %I:%M:%S %p"
            )
        )

        self.root.after(1000, self.tick)

    # ---------- TAB 1: PARK / EXIT ----------

    def build_entry_tab(self):
        tab = ttk.Frame(self.nb, padding=15)
        self.nb.add(tab, text="  Park / Exit  ")

        park = ttk.LabelFrame(
            tab,
            text="Park a Vehicle",
            padding=15
        )

        park.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 10)
        )

        ttk.Label(
            park,
            text="Vehicle Number:"
        ).grid(row=0, column=0, sticky="w", pady=6)

        self.number_var = tk.StringVar()

        ttk.Entry(
            park,
            textvariable=self.number_var,
            width=26
        ).grid(row=0, column=1, pady=6)

        ttk.Label(
            park,
            text="Owner Name:"
        ).grid(row=1, column=0, sticky="w", pady=6)

        self.owner_var = tk.StringVar()

        ttk.Entry(
            park,
            textvariable=self.owner_var,
            width=26
        ).grid(row=1, column=1, pady=6)

        ttk.Label(
            park,
            text="Vehicle Type:"
        ).grid(row=2, column=0, sticky="w", pady=6)

        self.type_var = tk.StringVar(value="4-Wheeler")

        ttk.Combobox(
            park,
            textvariable=self.type_var,
            values=list(VEHICLE_TYPES),
            state="readonly",
            width=23
        ).grid(row=2, column=1, pady=6)

        ttk.Button(
            park,
            text="Park Vehicle",
            command=self.do_park
        ).grid(
            row=3,
            column=0,
            columnspan=2,
            pady=12,
            ipadx=20
        )

        # EXIT FORM

        out = ttk.LabelFrame(
            tab,
            text="Vehicle Exit / Billing",
            padding=15
        )

        out.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=(0, 10),
            pady=(10, 0)
        )

        ttk.Label(
            out,
            text="Vehicle Number:"
        ).grid(row=0, column=0, sticky="w", pady=6)

        self.exit_var = tk.StringVar()

        ttk.Entry(
            out,
            textvariable=self.exit_var,
            width=26
        ).grid(row=0, column=1, pady=6)

        ttk.Button(
            out,
            text="Exit & Generate Bill",
            command=lambda: self.do_exit(
                self.exit_var.get()
            )
        ).grid(
            row=1,
            column=0,
            columnspan=2,
            pady=12,
            ipadx=20
        )

        # RATES AND AVAILABILITY

        info = ttk.LabelFrame(
            tab,
            text="Rates & Availability",
            padding=15
        )

        info.grid(
            row=0,
            column=1,
            rowspan=2,
            sticky="nsew"
        )

        for col, h in enumerate(
            ["Type", "Rate/hr", "Free", "Total"]
        ):
            ttk.Label(
                info,
                text=h,
                font=("Segoe UI", 10, "bold")
            ).grid(
                row=0,
                column=col,
                padx=10,
                pady=4
            )

        self.avail_labels = {}

        for r, (vtype, cfg) in enumerate(
            VEHICLE_TYPES.items(), start=1
        ):
            ttk.Label(
                info,
                text=vtype
            ).grid(
                row=r,
                column=0,
                sticky="w",
                padx=10,
                pady=6
            )

            ttk.Label(
                info,
                text=f"Rs. {cfg['rate']}"
            ).grid(row=r, column=1, padx=10)

            lbl = ttk.Label(
                info,
                text="",
                font=("Segoe UI", 10, "bold")
            )

            lbl.grid(row=r, column=2, padx=10)
            self.avail_labels[vtype] = lbl

            ttk.Label(
                info,
                text=str(cfg["slots"])
            ).grid(row=r, column=3, padx=10)

        ttk.Label(
            info,
            text="* Minimum charge: 1 hour. Part of an hour is\n"
                 "  counted as a full hour.",
            foreground="#555"
        ).grid(
            row=6,
            column=0,
            columnspan=4,
            sticky="w",
            padx=10,
            pady=(15, 0)
        )

        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)

    # ---------- TAB 2: SLOT MAP ----------

    def build_map_tab(self):
        tab = ttk.Frame(self.nb, padding=10)
        self.nb.add(tab, text="  Slot Map  ")

        legend = ttk.Frame(tab)
        legend.pack(anchor="w", pady=(0, 6))

        tk.Label(
            legend,
            bg=FREE_COLOR,
            width=2
        ).pack(side="left")

        ttk.Label(
            legend,
            text=" Free     "
        ).pack(side="left")

        tk.Label(
            legend,
            bg=BUSY_COLOR,
            width=2
        ).pack(side="left")

        ttk.Label(
            legend,
            text=" Occupied (click a red slot to see details / exit)"
        ).pack(side="left")

        self.slot_buttons = {}

        for vtype in VEHICLE_TYPES:
            box = ttk.LabelFrame(
                tab,
                text=vtype,
                padding=8
            )

            box.pack(fill="x", pady=5)

            for i, slot in enumerate(
                self.ps.slot_ids(vtype)
            ):
                b = tk.Button(
                    box,
                    text=slot,
                    width=5,
                    fg="white",
                    bg=FREE_COLOR,
                    activebackground=FREE_COLOR,
                    command=lambda s=slot: self.slot_clicked(s)
                )

                b.grid(
                    row=i // 10,
                    column=i % 10,
                    padx=3,
                    pady=3
                )
                self.slot_buttons[slot] = b

    def slot_clicked(self, slot):
        v = self.ps.parked.get(slot)

        if not v:
            messagebox.showinfo(
                "Slot " + slot,
                "This slot is free."
            )
            return

        msg = (
            f"Slot: {slot}\n"
            f"Vehicle: {v['number']}\n"
            f"Owner: {v['owner']}\n"
            f"Type: {v['type']}\n"
            f"Entry: {v['entry']}\n"
            f"Parked for: {format_duration(v['entry'])}\n\n"
            "Exit this vehicle now?"
        )

        if messagebox.askyesno("Slot Details", msg):
            self.do_exit(v["number"])

    # ---------- TAB 3: PARKED VEHICLES ----------

    def build_parked_tab(self):
        tab = ttk.Frame(self.nb, padding=10)
        self.nb.add(tab, text="  Parked Vehicles  ")

        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(0, 6))

        ttk.Label(
            bar,
            text="Search:"
        ).pack(side="left")

        self.search_var = tk.StringVar()

        self.search_var.trace_add(
            "write",
            lambda *a: self.refresh_parked()
        )

        ttk.Entry(
            bar,
            textvariable=self.search_var,
            width=25
        ).pack(side="left", padx=6)

        self.count_label = ttk.Label(bar, text="")
        self.count_label.pack(side="right")

        cols = (
            "Slot",
            "Vehicle No",
            "Owner",
            "Type",
            "Entry Time",
            "Duration"
        )

        self.parked_tree = ttk.Treeview(
            tab,
            columns=cols,
            show="headings",
            height=15
        )

        for c, w in zip(
            cols,
            (60, 120, 130, 110, 160, 90)
        ):
            self.parked_tree.heading(c, text=c)
            self.parked_tree.column(
                c,
                width=w,
                anchor="center"
            )

        self.parked_tree.pack(
            fill="both",
            expand=True
        )

    # ---------- TAB 4: HISTORY ----------

    def build_history_tab(self):
        tab = ttk.Frame(self.nb, padding=10)
        self.nb.add(tab, text="  History & Revenue  ")

        self.revenue_label = ttk.Label(
            tab,
            font=("Segoe UI", 12, "bold")
        )

        self.revenue_label.pack(
            anchor="w",
            pady=(0, 6)
        )

        cols = (
            "Vehicle No",
            "Type",
            "Slot",
            "Entry",
            "Exit",
            "Hours",
            "Fee (Rs)"
        )

        self.hist_tree = ttk.Treeview(
            tab,
            columns=cols,
            show="headings",
            height=15
        )

        for c, w in zip(
            cols,
            (110, 110, 60, 150, 150, 60, 80)
        ):
            self.hist_tree.heading(c, text=c)
            self.hist_tree.column(
                c,
                width=w,
                anchor="center"
            )

        self.hist_tree.pack(
            fill="both",
            expand=True
        )

    # ---------- ACTIONS ----------

    def do_park(self):
        try:
            slot = self.ps.park(
                self.number_var.get(),
                self.owner_var.get(),
                self.type_var.get()
            )

        except ValueError as e:
            messagebox.showwarning(
                "Cannot Park",
                str(e)
            )
            return

        messagebox.showinfo(
            "Parked",
            f"Vehicle parked successfully.\nAssigned slot: {slot}"
        )

        self.number_var.set("")
        self.owner_var.set("")
        self.refresh_all()

    def do_exit(self, number):
        try:
            r = self.ps.exit_vehicle(number)

        except ValueError as e:
            messagebox.showwarning(
                "Cannot Exit",
                str(e)
            )
            return

        bill = (
            "------ PARKING BILL ------\n"
            f"Vehicle No : {r['number']}\n"
            f"Owner      : {r['owner']}\n"
            f"Type       : {r['type']}\n"
            f"Slot       : {r['slot']}\n"
            f"Entry      : {r['entry']}\n"
            f"Exit       : {r['exit']}\n"
            f"Hours      : {r['hours']}\n"
            f"Rate/hour  : Rs. {VEHICLE_TYPES[r['type']]['rate']}\n"
            "--------------------------\n"
            f"TOTAL FEE  : Rs. {r['fee']}"
        )

        messagebox.showinfo("Bill", bill)

        self.exit_var.set("")
        self.refresh_all()

    # ---------- REFRESH ----------

    def refresh_all(self):

        # Availability

        for vtype, lbl in self.avail_labels.items():
            free = self.ps.free_count(vtype)

            lbl.config(
                text=str(free),
                foreground="green" if free else "red"
            )

        # Slot map colours

        for slot, btn in self.slot_buttons.items():
            color = (
                BUSY_COLOR
                if slot in self.ps.parked
                else FREE_COLOR
            )

            btn.config(
                bg=color,
                activebackground=color
            )

        self.refresh_parked()

        # History

        self.hist_tree.delete(
            *self.hist_tree.get_children()
        )

        for r in reversed(self.ps.history):
            self.hist_tree.insert(
                "",
                "end",
                values=(
                    r["number"],
                    r["type"],
                    r["slot"],
                    r["entry"],
                    r["exit"],
                    r["hours"],
                    r["fee"]
                )
            )

        self.revenue_label.config(
            text=(
                f"Total Revenue: Rs. {self.ps.total_revenue()}    |    "
                f"Vehicles served: {len(self.ps.history)}"
            )
        )

    def refresh_parked(self):
        self.parked_tree.delete(
            *self.parked_tree.get_children()
        )

        key = self.search_var.get().strip().upper()
        shown = 0

        for slot in sorted(self.ps.parked):
            v = self.ps.parked[slot]

            if (
                key
                and key not in v["number"]
                and key not in v["owner"].upper()
            ):
                continue

            self.parked_tree.insert(
                "",
                "end",
                values=(
                    slot,
                    v["number"],
                    v["owner"],
                    v["type"],
                    v["entry"],
                    format_duration(v["entry"])
                )
            )

            shown += 1

        self.count_label.config(
            text=(
                f"Showing {shown} of "
                f"{len(self.ps.parked)} parked vehicles"
            )
        )

# ---------------- MAIN PROGRAM ---------------------

if __name__ == "__main__":
    root = tk.Tk()
    ParkingApp(root)
    root.mainloop()