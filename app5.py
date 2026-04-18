import tkinter as tk
from tkinter import messagebox
import matplotlib.pyplot as plt
from collections import defaultdict

questions = [
    {
        "question": "What is the capital of France?",
        "options": ["Paris", "London", "Berlin", "Madrid"],
        "answer": "Paris",
        "explanation": "Paris is the capital city of France."
    },
    {
        "question": "Which planet is known as the Red Planet?",
        "options": ["Earth", "Venus", "Mars", "Jupiter"],
        "answer": "Mars",
        "explanation": "Mars appears red due to iron oxide (rust) on its surface."
    }
]

mistake_reasons = [
    "Misunderstood the question",
    "Didn’t know the concept",
    "Confused between options",
    "Misread the question",
    "Guessed randomly"
]

student_answers = []
mistake_stats = defaultdict(int)
option_stats = [defaultdict(int) for _ in questions]
test_duration_minutes = 0  # Default 0, set by teacher


class EdumetricsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Edumetrics")
        self.name = ""
        self.current_q = 0
        self.remaining_time = 0
        self.timer_running = False
        self.timer_label = None
        self.wrong_indices = []

        self.main_frame = tk.Frame(root)
        self.main_frame.pack(padx=20, pady=20)

        self.build_welcome()

    def clear_frame(self):
        """Clear all widgets from the main frame."""
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def build_welcome(self):
        """Build the welcome screen."""
        self.clear_frame()
        tk.Label(self.main_frame, text="Welcome to Edumetrics", font=("Arial", 16)).pack(pady=10)
        tk.Label(self.main_frame, text="Choose your role:").pack(pady=5)

        tk.Button(self.main_frame, text="Student", command=self.student_login).pack(pady=5)
        tk.Button(self.main_frame, text="Teacher", command=self.teacher_login).pack(pady=5)

    def student_login(self):
        """Build the student login screen."""
        self.clear_frame()
        tk.Label(self.main_frame, text="Student Login", font=("Arial", 14)).pack(pady=10)
        tk.Label(self.main_frame, text="Enter your name:").pack()
        self.name_entry = tk.Entry(self.main_frame)
        self.name_entry.pack(pady=5)
        tk.Button(self.main_frame, text="Start Test", command=self.start_test).pack(pady=10)

    def start_test(self):
        """Start the test for the student."""
        self.name = self.name_entry.get().strip()
        if not self.name:
            messagebox.showerror("Error", "Please enter your name.")
            return
        self.current_q = 0
        student_answers.clear()
        self.wrong_indices.clear()
        self.start_timer(test_duration_minutes)
        self.build_question()

    def start_timer(self, duration):
        """Start the timer with the given duration in minutes."""
        self.remaining_time = duration * 60  # Convert minutes to seconds
        self.timer_running = True
        self.update_timer()

    def update_timer(self):
        """Update the timer label every second."""
        if self.timer_label:
            self.timer_label.destroy()

        mins, secs = divmod(self.remaining_time, 60)
        self.timer_label = tk.Label(self.main_frame, text=f"Time Left: {mins:02}:{secs:02}", font=("Arial", 12), fg="red")
        self.timer_label.pack(anchor="ne")

        if self.remaining_time > 0 and self.timer_running:
            self.remaining_time -= 1
            self.root.after(1000, self.update_timer)
        elif self.timer_running:
            self.timer_label.config(text="Time's up!")
            self.timer_running = False
            messagebox.showinfo("Time's up", "Time is up! Auto-submitting the test.")
            self.show_results()

    def build_question(self):
        """Build the current question screen."""
        self.clear_frame()
        if self.current_q >= len(questions):
            self.show_results()
            return

        # self.update_timer()

        q = questions[self.current_q]
        tk.Label(self.main_frame, text=f"Q{self.current_q + 1}: {q['question']}", font=("Arial", 12)).pack(anchor="w")

        self.answer_var = tk.StringVar()
        for opt in q["options"]:
            tk.Radiobutton(self.main_frame, text=opt, variable=self.answer_var, value=opt).pack(anchor="w")

        tk.Button(self.main_frame, text="Next", command=self.save_answer).pack(pady=10)

    def save_answer(self):
        """Save the student's answer and move to the next question."""
        selected = self.answer_var.get()
        if not selected:
            messagebox.showwarning("Warning", "Please select an option.")
            return
        student_answers.append(selected)
        option_stats[self.current_q][selected] += 1
        self.current_q += 1
        self.build_question()

    def show_results(self):
        """Show the test results."""
        self.timer_running = False
        self.clear_frame()
        score = 0
        self.wrong_indices = []

        for i, ans in enumerate(student_answers):
            if ans == questions[i]["answer"]:
                score += 1
            else:
                self.wrong_indices.append(i)

        tk.Label(self.main_frame, text=f"Test Completed!", font=("Arial", 14)).pack()
        tk.Label(self.main_frame, text=f"{self.name}, your score is {score} / {len(questions)}").pack(pady=10)

        for i, q in enumerate(questions):
            frame = tk.Frame(self.main_frame, pady=5, padx=5, bd=1, relief="groove")
            frame.pack(fill="x", pady=2)

            tk.Label(frame, text=f"Q{i+1}: {q['question']}", font=("Arial", 10, "bold")).pack(anchor="w")
            student_ans = student_answers[i] if i < len(student_answers) else "Not answered"
            correct_ans = q["answer"]
            ans_color = "green" if student_ans == correct_ans else "red"
            tk.Label(frame, text=f"Your answer: {student_ans}", fg=ans_color).pack(anchor="w")
            tk.Label(frame, text=f"Correct answer: {correct_ans}").pack(anchor="w")
            tk.Label(frame, text=f"Explanation: {q['explanation']}", wraplength=500, fg="blue").pack(anchor="w")

        if self.wrong_indices:
            tk.Button(self.main_frame, text="Explain Mistakes", command=self.ask_reasons).pack(pady=10)
        else:
            tk.Button(self.main_frame, text="View Analytics", command=self.show_analytics).pack(pady=10)

    def ask_reasons(self):
        """Ask reasons for each mistake."""
        self.clear_frame()
        self.reason_vars = []

        tk.Label(self.main_frame, text="Help us understand your mistakes", font=("Arial", 12)).pack(pady=10)
        for idx in self.wrong_indices:
            q_text = questions[idx]["question"]
            tk.Label(self.main_frame, text=f"Q{idx+1}: {q_text}", wraplength=500).pack(anchor="w", pady=2)
            var = tk.StringVar(value=mistake_reasons[0])
            self.reason_vars.append(var)
            tk.OptionMenu(self.main_frame, var, *mistake_reasons).pack(anchor="w")

        tk.Button(self.main_frame, text="Submit Reasons", command=self.save_mistake_reasons).pack(pady=10)

    def save_mistake_reasons(self):
        """Save reasons and show analytics."""
        for var in self.reason_vars:
            reason = var.get()
            mistake_stats[reason] += 1
        self.show_analytics()

    def show_analytics(self):
        """Show mistake analytics in a chart."""
        self.clear_frame()
        tk.Label(self.main_frame, text="Mistake Analytics", font=("Arial", 14)).pack(pady=10)

        if not mistake_stats:
            tk.Label(self.main_frame, text="No mistakes were made!").pack()
            return

        plt.figure(figsize=(8, 4))
        plt.bar(mistake_stats.keys(), mistake_stats.values(), color="skyblue")
        plt.title("Reasons for Mistakes")
        plt.ylabel("Count")
        plt.xticks(rotation=30, ha='right')
        plt.tight_layout()
        plt.show()

        tk.Button(self.main_frame, text="Back to Home", command=self.build_welcome).pack(pady=10)

    def teacher_login(self):
        """Build the teacher login screen."""
        self.clear_frame()
        tk.Label(self.main_frame, text="Teacher Panel", font=("Arial", 14)).pack(pady=10)

        tk.Label(self.main_frame, text="Enter question:").pack()
        self.new_question_text = tk.Entry(self.main_frame, width=60)
        self.new_question_text.pack(pady=5)

        tk.Label(self.main_frame, text="Enter 4 options (comma-separated):").pack()
        self.option_entry = tk.Entry(self.main_frame, width=60)
        self.option_entry.pack(pady=5)

        tk.Label(self.main_frame, text="Correct answer:").pack()
        self.correct_entry = tk.Entry(self.main_frame, width=30)
        self.correct_entry.pack(pady=5)

        tk.Label(self.main_frame, text="Explanation:").pack()
        self.explanation_entry = tk.Entry(self.main_frame, width=70)
        self.explanation_entry.pack(pady=5)

        tk.Label(self.main_frame, text="Set time limit (minutes):").pack()
        self.time_limit_entry = tk.Entry(self.main_frame, width=10)
        self.time_limit_entry.pack(pady=5)

        tk.Button(self.main_frame, text="Add Question", command=self.save_new_question).pack(pady=10)
        tk.Button(self.main_frame, text="Back to Home", command=self.build_welcome).pack(pady=5)

    def save_new_question(self):
        """Save a new question added by the teacher."""
        global test_duration_minutes
        q_text = self.new_question_text.get().strip()
        options = [opt.strip() for opt in self.option_entry.get().split(",")]
        correct = self.correct_entry.get().strip()
        explanation = self.explanation_entry.get().strip()
        time_limit = self.time_limit_entry.get().strip()

        if not q_text or len(options) != 4 or correct not in options or not explanation or not time_limit:
            messagebox.showerror("Error", "Fill all fields correctly including time limit.")
            return

        try:
            test_duration_minutes = int(time_limit)
        except ValueError:
            messagebox.showerror("Error", "Time limit must be an integer.")
            return

        new_q = {
            "question": q_text,
            "options": options,
            "answer": correct,
            "explanation": explanation
        }

        questions.append(new_q)
        option_stats.append(defaultdict(int))

        messagebox.showinfo("Success", f"Question added. Time set to {test_duration_minutes} minute(s).")
        self.new_question_text.delete(0, tk.END)
        self.option_entry.delete(0, tk.END)
        self.correct_entry.delete(0, tk.END)
        self.explanation_entry.delete(0, tk.END)
        self.time_limit_entry.delete(0, tk.END)

    def on_closing(self):
        """Handle application closure gracefully."""
        if messagebox.askokcancel("Quit", "Do you want to quit?"):
            self.timer_running = False
            self.root.destroy()


# Run the app
root = tk.Tk()
app = EdumetricsApp(root)
root.protocol("WM_DELETE_WINDOW", app.on_closing)
root.mainloop()
