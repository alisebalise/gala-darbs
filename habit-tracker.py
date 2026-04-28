
from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict, field
from typing import Any

import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk


APP_TITLE = "Ieradumu izsekotājs"
DATA_FILE = "habits_data.json"
DAYS = ["P", "O", "T", "C", "Pk", "S", "Sv"]


@dataclass
class Habit:
    id: int
    name: str
    habit_type: str  # "boolean" or "number"
    goal: float = 1
    unit: str = "reize"
    history: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.history:
            self.history = {
                day: False if self.habit_type == "boolean" else 0
                for day in DAYS
            }

    def progress_percent(self) -> int:
        completed = 0
        for day in DAYS:
            value = self.history.get(day, False if self.habit_type == "boolean" else 0)
            if self.habit_type == "boolean":
                if value is True:
                    completed += 1
            else:
                try:
                    if float(value) >= float(self.goal):
                        completed += 1
                except (TypeError, ValueError):
                    pass
        return round((completed / len(DAYS)) * 100)


class HabitRepository:
    """Atbild par datu saglabāšanu un ielādi no JSON faila."""

    def __init__(self, file_path: str) -> None:
        self.file_path = file_path

    def load(self) -> list[Habit]:
        if not os.path.exists(self.file_path):
            return self.default_habits()

        try:
            with open(self.file_path, "r", encoding="utf-8") as file:
                raw_data = json.load(file)
        except (json.JSONDecodeError, OSError):
            messagebox.showwarning(
                "Datu kļūda",
                "Datu fails ir bojāts vai nav nolasāms. Tiks ielādēti noklusējuma dati.",
            )
            return self.default_habits()

        habits: list[Habit] = []
        for item in raw_data:
            try:
                habits.append(
                    Habit(
                        id=int(item["id"]),
                        name=str(item["name"]),
                        habit_type=str(item["habit_type"]),
                        goal=float(item.get("goal", 1)),
                        unit=str(item.get("unit", "reize")),
                        history=dict(item.get("history", {})),
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue

        return habits if habits else self.default_habits()

    def save(self, habits: list[Habit]) -> None:
        try:
            with open(self.file_path, "w", encoding="utf-8") as file:
                json.dump([asdict(habit) for habit in habits], file, ensure_ascii=False, indent=2)
        except OSError:
            messagebox.showerror("Saglabāšanas kļūda", "Neizdevās saglabāt ieradumu datus.")

    @staticmethod
    def default_habits() -> list[Habit]:
        return [
            Habit(
                id=1,
                name="Dzert ūdeni",
                habit_type="number",
                goal=8,
                unit="glāzes",
                history={"P": 6, "O": 8, "T": 7, "C": 8, "Pk": 5, "S": 0, "Sv": 0},
            ),
            Habit(
                id=2,
                name="Rīta skrējiens",
                habit_type="boolean",
                goal=1,
                unit="reize",
                history={"P": True, "O": True, "T": False, "C": True, "Pk": False, "S": False, "Sv": False},
            ),
        ]


class HabitTrackerApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("green")

        self.title(APP_TITLE)
        self.geometry("1180x720")
        self.minsize(980, 620)

        self.repository = HabitRepository(DATA_FILE)
        self.habits: list[Habit] = self.repository.load()
        self.selected_habit_id: int | None = self.habits[0].id if self.habits else None
        self.editing_habit_id: int | None = None

        self.name_var = tk.StringVar()
        self.type_var = tk.StringVar(value="Jā/Nē")
        self.goal_var = tk.StringVar(value="1")
        self.unit_var = tk.StringVar(value="reize")
        self.status_var = tk.StringVar(value="Gatavs darbam.")

        self.configure(fg_color="#f3f0ef")
        self.build_layout()
        self.refresh_all()

    def build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.header = ctk.CTkFrame(self, corner_radius=18, fg_color="#ddd9d8")
        self.header.grid(row=0, column=0, columnspan=2, padx=18, pady=(18, 10), sticky="ew")
        self.header.grid_columnconfigure(1, weight=1)

        self.title_label = ctk.CTkLabel(
            self.header,
            text=APP_TITLE,
            font=ctk.CTkFont(size=26, weight="bold"),
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=18, sticky="w")

        self.summary_label = ctk.CTkLabel(
            self.header,
            text="Kopējais progress: 0%",
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        self.summary_label.grid(row=0, column=1, padx=20, pady=18, sticky="e")

        self.left_panel = ctk.CTkFrame(self, corner_radius=18, fg_color="#e8e4e3", width=330)
        self.left_panel.grid(row=1, column=0, padx=(18, 10), pady=(0, 18), sticky="nsew")
        self.left_panel.grid_propagate(False)

        self.right_panel = ctk.CTkFrame(self, corner_radius=18, fg_color="#e8e4e3")
        self.right_panel.grid(row=1, column=1, padx=(10, 18), pady=(0, 18), sticky="nsew")
        self.right_panel.grid_rowconfigure(1, weight=1)
        self.right_panel.grid_columnconfigure(0, weight=1)

        self.build_form()
        self.build_habit_area()

    def build_form(self) -> None:
        ctk.CTkLabel(
            self.left_panel,
            text="Jauns / rediģējams ieradums",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=18, pady=(18, 8))

        ctk.CTkLabel(self.left_panel, text="Nosaukums").pack(anchor="w", padx=18)
        self.name_entry = ctk.CTkEntry(self.left_panel, textvariable=self.name_var, placeholder_text="Piemēram, lasīt 20 min")
        self.name_entry.pack(fill="x", padx=18, pady=(2, 10))

        ctk.CTkLabel(self.left_panel, text="Tips").pack(anchor="w", padx=18)
        self.type_menu = ctk.CTkOptionMenu(
            self.left_panel,
            values=["Jā/Nē", "Skaitlisks"],
            variable=self.type_var,
            command=lambda _: self.update_goal_fields_state(),
        )
        self.type_menu.pack(fill="x", padx=18, pady=(2, 10))

        ctk.CTkLabel(self.left_panel, text="Mērķis").pack(anchor="w", padx=18)
        self.goal_entry = ctk.CTkEntry(self.left_panel, textvariable=self.goal_var)
        self.goal_entry.pack(fill="x", padx=18, pady=(2, 10))

        ctk.CTkLabel(self.left_panel, text="Mērvienība").pack(anchor="w", padx=18)
        self.unit_entry = ctk.CTkEntry(self.left_panel, textvariable=self.unit_var)
        self.unit_entry.pack(fill="x", padx=18, pady=(2, 14))

        self.save_button = ctk.CTkButton(self.left_panel, text="+ Pievienot ieradumu", command=self.save_habit_from_form)
        self.save_button.pack(fill="x", padx=18, pady=(0, 8))

        self.cancel_button = ctk.CTkButton(
            self.left_panel,
            text="Atcelt rediģēšanu",
            fg_color="#9ca3af",
            hover_color="#6b7280",
            command=self.clear_form,
        )
        self.cancel_button.pack(fill="x", padx=18, pady=(0, 16))

        ctk.CTkLabel(
            self.left_panel,
            text="Lietošana",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=18, pady=(10, 4))

        help_text = (
            "1. Izveido ieradumu.\n"
            "2. Izvēlies Jā/Nē vai skaitlisku tipu.\n"
            "3. Atzīmē progresu pa nedēļas dienām.\n"
            "4. Skaties procentu un diagrammu.\n"
            "5. Dati saglabājas habits_data.json failā."
        )
        ctk.CTkLabel(self.left_panel, text=help_text, justify="left", wraplength=280).pack(anchor="w", padx=18, pady=(0, 12))

        self.status_label = ctk.CTkLabel(self.left_panel, textvariable=self.status_var, wraplength=280, text_color="#166534")
        self.status_label.pack(anchor="w", padx=18, pady=(8, 0))

    def build_habit_area(self) -> None:
        top = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        top.grid(row=0, column=0, padx=18, pady=(18, 8), sticky="ew")
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(top, text="Mani ieradumi", font=ctk.CTkFont(size=22, weight="bold")).grid(row=0, column=0, sticky="w")

        self.habit_scroll = ctk.CTkScrollableFrame(self.right_panel, corner_radius=14, fg_color="#f7f5f4")
        self.habit_scroll.grid(row=1, column=0, padx=18, pady=(0, 12), sticky="nsew")
        self.habit_scroll.grid_columnconfigure(0, weight=1)

        self.stats_frame = ctk.CTkFrame(self.right_panel, corner_radius=14, fg_color="#f7f5f4")
        self.stats_frame.grid(row=2, column=0, padx=18, pady=(0, 18), sticky="ew")

    def validate_form(self) -> tuple[bool, str, str, float, str]:
        name = self.name_var.get().strip()
        visible_type = self.type_var.get()
        habit_type = "number" if visible_type == "Skaitlisks" else "boolean"
        unit = self.unit_var.get().strip() or "reize"

        if not name:
            return False, "Nosaukums nedrīkst būt tukšs.", habit_type, 1, unit

        try:
            goal = float(self.goal_var.get().replace(",", "."))
        except ValueError:
            return False, "Mērķim jābūt skaitlim.", habit_type, 1, unit

        if goal <= 0:
            return False, "Mērķim jābūt lielākam par 0.", habit_type, goal, unit

        return True, name, habit_type, goal, unit

    def save_habit_from_form(self) -> None:
        is_valid, name_or_error, habit_type, goal, unit = self.validate_form()
        if not is_valid:
            messagebox.showerror("Nederīga ievade", name_or_error)
            self.status_var.set(name_or_error)
            return

        if self.editing_habit_id is None:
            new_id = max([habit.id for habit in self.habits], default=0) + 1
            habit = Habit(id=new_id, name=name_or_error, habit_type=habit_type, goal=goal, unit=unit)
            self.habits.append(habit)
            self.selected_habit_id = habit.id
            self.status_var.set("Ieradums pievienots.")
        else:
            habit = self.find_habit(self.editing_habit_id)
            if habit is None:
                self.status_var.set("Rediģējamais ieradums nav atrasts.")
                return

            old_type = habit.habit_type
            habit.name = name_or_error
            habit.habit_type = habit_type
            habit.goal = goal
            habit.unit = unit

            if old_type != habit_type:
                habit.history = {
                    day: False if habit_type == "boolean" else 0
                    for day in DAYS
                }

            self.selected_habit_id = habit.id
            self.status_var.set("Ieradums atjaunots.")

        self.repository.save(self.habits)
        self.clear_form()
        self.refresh_all()

    def clear_form(self) -> None:
        self.editing_habit_id = None
        self.name_var.set("")
        self.type_var.set("Jā/Nē")
        self.goal_var.set("1")
        self.unit_var.set("reize")
        self.save_button.configure(text="+ Pievienot ieradumu")
        self.update_goal_fields_state()

    def start_edit(self, habit: Habit) -> None:
        self.editing_habit_id = habit.id
        self.name_var.set(habit.name)
        self.type_var.set("Skaitlisks" if habit.habit_type == "number" else "Jā/Nē")
        self.goal_var.set(str(int(habit.goal) if habit.goal.is_integer() else habit.goal))
        self.unit_var.set(habit.unit)
        self.save_button.configure(text="Saglabāt izmaiņas")
        self.update_goal_fields_state()
        self.status_var.set(f"Rediģē: {habit.name}")

    def update_goal_fields_state(self) -> None:
        if self.type_var.get() == "Jā/Nē":
            self.goal_entry.configure(state="disabled")
            self.unit_entry.configure(state="disabled")
            self.goal_var.set("1")
            self.unit_var.set("reize")
        else:
            self.goal_entry.configure(state="normal")
            self.unit_entry.configure(state="normal")

    def delete_habit(self, habit: Habit) -> None:
        confirmed = messagebox.askyesno("Dzēst ieradumu", f"Vai tiešām dzēst '{habit.name}'?")
        if not confirmed:
            return

        self.habits = [item for item in self.habits if item.id != habit.id]
        self.selected_habit_id = self.habits[0].id if self.habits else None
        self.repository.save(self.habits)
        self.status_var.set("Ieradums dzēsts.")
        self.refresh_all()

    def find_habit(self, habit_id: int | None) -> Habit | None:
        return next((habit for habit in self.habits if habit.id == habit_id), None)

    def refresh_all(self) -> None:
        self.refresh_summary()
        self.refresh_habit_list()
        self.refresh_stats()

    def refresh_summary(self) -> None:
        if not self.habits:
            self.summary_label.configure(text="Kopējais progress: 0%")
            return
        average = round(sum(habit.progress_percent() for habit in self.habits) / len(self.habits))
        self.summary_label.configure(text=f"Kopējais progress: {average}%")

    def refresh_habit_list(self) -> None:
        for widget in self.habit_scroll.winfo_children():
            widget.destroy()

        if not self.habits:
            ctk.CTkLabel(self.habit_scroll, text="Nav izveidots neviens ieradums.").grid(row=0, column=0, padx=12, pady=12)
            return

        for row, habit in enumerate(self.habits):
            card = ctk.CTkFrame(self.habit_scroll, corner_radius=14, fg_color="#ffffff")
            card.grid(row=row, column=0, padx=8, pady=8, sticky="ew")
            card.grid_columnconfigure(0, weight=1)

            title = f"{habit.name}   [{habit.progress_percent()}%]"
            title_button = ctk.CTkButton(
                card,
                text=title,
                fg_color="#d9f3ef" if habit.id == self.selected_habit_id else "#eeeeee",
                text_color="#111827",
                hover_color="#c8e7e2",
                command=lambda habit_id=habit.id: self.select_habit(habit_id),
                anchor="w",
            )
            title_button.grid(row=0, column=0, padx=12, pady=(12, 8), sticky="ew")

            edit_button = ctk.CTkButton(card, text="Rediģēt", width=80, command=lambda h=habit: self.start_edit(h))
            edit_button.grid(row=0, column=1, padx=(0, 8), pady=(12, 8))

            delete_button = ctk.CTkButton(
                card,
                text="Dzēst",
                width=70,
                fg_color="#ef4444",
                hover_color="#dc2626",
                command=lambda h=habit: self.delete_habit(h),
            )
            delete_button.grid(row=0, column=2, padx=(0, 12), pady=(12, 8))

            days_frame = ctk.CTkFrame(card, fg_color="transparent")
            days_frame.grid(row=1, column=0, columnspan=3, padx=12, pady=(0, 12), sticky="ew")

            for col, day in enumerate(DAYS):
                day_box = ctk.CTkFrame(days_frame, corner_radius=10, fg_color="#f0eeee")
                day_box.grid(row=0, column=col, padx=4, sticky="nsew")
                days_frame.grid_columnconfigure(col, weight=1)

                ctk.CTkLabel(day_box, text=day, font=ctk.CTkFont(size=12, weight="bold")).pack(pady=(6, 2))

                if habit.habit_type == "boolean":
                    value = bool(habit.history.get(day, False))
                    text = "✓" if value else "×"
                    fg_color = "#9fded6" if value else "#ffffff"
                    ctk.CTkButton(
                        day_box,
                        text=text,
                        width=38,
                        height=30,
                        fg_color=fg_color,
                        text_color="#111827",
                        hover_color="#c8e7e2",
                        command=lambda h=habit, d=day: self.toggle_boolean(h, d),
                    ).pack(pady=(0, 8))
                else:
                    value_var = tk.StringVar(value=str(habit.history.get(day, 0)))
                    entry = ctk.CTkEntry(day_box, textvariable=value_var, width=58, justify="center")
                    entry.pack(padx=4, pady=(0, 8))
                    entry.bind("<FocusOut>", lambda event, h=habit, d=day, var=value_var: self.update_numeric(h, d, var.get()))
                    entry.bind("<Return>", lambda event, h=habit, d=day, var=value_var: self.update_numeric(h, d, var.get()))

    def select_habit(self, habit_id: int) -> None:
        self.selected_habit_id = habit_id
        self.refresh_all()

    def toggle_boolean(self, habit: Habit, day: str) -> None:
        habit.history[day] = not bool(habit.history.get(day, False))
        self.repository.save(self.habits)
        self.refresh_all()

    def update_numeric(self, habit: Habit, day: str, raw_value: str) -> None:
        try:
            value = float(raw_value.replace(",", "."))
        except ValueError:
            messagebox.showerror("Nederīga ievade", "Progresa vērtībai jābūt skaitlim.")
            self.refresh_all()
            return

        if value < 0:
            messagebox.showerror("Nederīga ievade", "Progresa vērtība nedrīkst būt negatīva.")
            self.refresh_all()
            return

        habit.history[day] = value
        self.repository.save(self.habits)
        self.refresh_all()

    def refresh_stats(self) -> None:
        for widget in self.stats_frame.winfo_children():
            widget.destroy()

        habit = self.find_habit(self.selected_habit_id)
        if habit is None:
            ctk.CTkLabel(self.stats_frame, text="Statistika nav pieejama.").pack(padx=12, pady=12)
            return

        ctk.CTkLabel(
            self.stats_frame,
            text=f"Statistika: {habit.name}",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=16, pady=(12, 4))

        chart = tk.Canvas(self.stats_frame, height=150, bg="#f7f5f4", highlightthickness=0)
        chart.pack(fill="x", padx=16, pady=(4, 14))
        self.draw_chart(chart, habit)

    def draw_chart(self, canvas: tk.Canvas, habit: Habit) -> None:
        self.update_idletasks()
        width = max(canvas.winfo_width(), 700)
        height = 135
        left = 25
        bottom = 115
        bar_width = max(28, (width - 80) // len(DAYS) - 18)

        canvas.delete("all")
        canvas.create_line(left, bottom, width - 20, bottom, fill="#9ca3af")

        for index, day in enumerate(DAYS):
            if habit.habit_type == "boolean":
                raw = 100 if habit.history.get(day, False) else 0
            else:
                try:
                    raw = min(100, (float(habit.history.get(day, 0)) / float(habit.goal)) * 100)
                except (TypeError, ValueError, ZeroDivisionError):
                    raw = 0

            bar_height = max(4, int((raw / 100) * 90))
            x1 = left + index * ((width - 80) / len(DAYS)) + 12
            y1 = bottom - bar_height
            x2 = x1 + bar_width
            y2 = bottom

            canvas.create_rectangle(x1, y1, x2, y2, fill="#9fded6", outline="#83c5be")
            canvas.create_text((x1 + x2) / 2, bottom + 12, text=day, fill="#374151")
            canvas.create_text((x1 + x2) / 2, y1 - 8, text=f"{round(raw)}%", fill="#374151", font=("Arial", 9))


def main() -> None:
    app = HabitTrackerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
