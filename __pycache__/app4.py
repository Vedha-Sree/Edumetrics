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

# Global dictionary to hold student results keyed by unique student names
student_scores = {}

class EdumetricsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Edumetrics")
        self.name = ""
        self.current_q = 0
        self.remaining_time = 0
        self.timer_running = False

        self.main_frame = tk.Frame(root)
        self.main_frame.pack(padx=20, pady=20)

        self.build_welcome()

    def clear_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def build_welcome(self):
        self.clear_frame()
        tk.Label(self.main_frame, text="Welcome to Edumetrics", font=("Arial", 16)).pack(pady=10)
        tk.Label(self.main_frame, text="Choose your role:").pack(pady=5)

        tk.Button(self.main_frame, text="Student", command=self.student_login).pack(pady=5)
        tk.Button(self.main_frame, text="Teacher", command=self.teacher_login).pack(pady=5)

    def student_login(self):
        self.clear_frame()
        tk.Label(self.main_frame, text="Student Login", font=("Arial", 14)).pack(pady=10)
        tk.Label(self.main_frame, text="Enter your name:").pack()
        self.name_entry = tk.Entry(self.main_frame)
        self.name_entry.pack(pady=5)
        tk.Button(self.main_frame, text="Start Test", command=self.start_test).pack(pady=10)

    def start_test(self):
        self.name = self.name_entry.get().strip()
        if not self.name:
            messagebox.showerror("Error", "Please enter your name.")
            return
        if self.name in student_scores:
            messagebox.showerror("Error", "This name is already taken. Please enter a unique name.")
            return

        self.current_q = 0
        student_answers.clear()
        self.remaining_time = test_duration_minutes * 60

        self.clear_frame()
        self.timer_label = tk.Label(self.main_frame, text="", font=("Arial", 12), fg="red")
        self.timer_label.pack()
        self.timer_running = True
        self.update_timer()  # Start timer updates in main thread

        self.build_question()

    def update_timer(self):
        if not self.timer_running:
            return
        mins = self.remaining_time // 60
        secs = self.remaining_time % 60
        self.timer_label.config(text=f"Time Left: {mins:02}:{secs:02}")
        if self.remaining_time > 0:
            self.remaining_time -= 1
            # Schedule this method to run again after 1 second (1000 ms)
            self.root.after(1000, self.update_timer)
        else:
            self.timer_running = False
            messagebox.showinfo("Time's up", "Time is up! Auto-submitting the test.")
            self.show_results()

    def build_question(self):
        self.clear_frame()
        # Re-add timer label on every question page (optional UI choice)
        self.timer_label.pack()

        if self.current_q >= len(questions):
            self.timer_running = False
            self.show_results()
            return

        q = questions[self.current_q]
        tk.Label(self.main_frame, text=f"Q{self.current_q + 1}: {q['question']}", font=("Arial", 12)).pack(anchor="w")

        self.answer_var = tk.StringVar()
        for opt in q["options"]:
            tk.Radiobutton(self.main_frame, text=opt, variable=self.answer_var, value=opt).pack(anchor="w")

        tk.Button(self.main_frame, text="Next", command=self.save_answer).pack(pady=10)

    def save_answer(self):
        selected = self.answer_var.get()
        if not selected:
            messagebox.showwarning("Warning", "Please select an option.")
            return
        student_answers.append(selected)
        option_stats[self.current_q][selected] += 1
        self.current_q += 1
        self.build_question()

    def show_results(self):
        self.timer_running = False
        self.clear_frame()
        score = 0
        self.wrong_indices = []

        for i, ans in enumerate(student_answers):
            if ans == questions[i]["answer"]:
                score += 1
            else:
                self.wrong_indices.append(i)

        student_scores[self.name] = score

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
        self.clear_frame()
        if not self.wrong_indices:
            self.show_analytics()
            return

        self.current_wrong = self.wrong_indices.pop(0)
        q = questions[self.current_wrong]

        tk.Label(self.main_frame, text=f"Q{self.current_wrong + 1}: {q['question']}", font=("Arial", 12)).pack(anchor="w")
        tk.Label(self.main_frame, text=f"Your answer: {student_answers[self.current_wrong]}").pack(anchor="w")
        tk.Label(self.main_frame, text=f"Correct answer: {q['answer']}").pack(anchor="w")

        self.reason_var = tk.StringVar()
        for reason in mistake_reasons:
            tk.Radiobutton(self.main_frame, text=reason, variable=self.reason_var, value=reason).pack(anchor="w")

        tk.Button(self.main_frame, text="Submit Reason", command=self.save_reason).pack(pady=10)

    def save_reason(self):
        reason = self.reason_var.get()
        if not reason:
            messagebox.showwarning("Warning", "Please select a reason.")
            return
        mistake_stats[reason] += 1
        if self.wrong_indices:
            self.ask_reasons()
        else:
            self.show_analytics()

    def show_analytics(self):
        self.clear_frame()
        tk.Label(self.main_frame, text="Analytics", font=("Arial", 14)).pack(pady=10)

        tk.Label(self.main_frame, text="Answer Choices per Question:").pack(anchor="w")
        for i, q in enumerate(questions):
            tk.Label(self.main_frame, text=f"Q{i+1}: {q['question']}").pack(anchor="w")
            for opt, count in option_stats[i].items():
                tk.Label(self.main_frame, text=f" {opt}: {count}").pack(anchor="w")

        tk.Button(self.main_frame, text="Show Mistake Reasons Chart", command=self.plot_mistakes).pack(pady=10)
        tk.Button(self.main_frame, text="Restart", command=self.build_welcome).pack(pady=5)

    def plot_mistakes(self):
        if not mistake_stats:
            messagebox.showinfo("Info", "No mistakes to show.")
            return

        reasons = list(mistake_stats.keys())
        counts = [mistake_stats[r] for r in reasons]

        plt.figure(figsize=(8, 5))
        plt.bar(reasons, counts, color='skyblue')
        plt.xlabel("Reason for Mistake")
        plt.ylabel("Count")
        plt.title("Most Common Mistake Reasons")
        plt.xticks(rotation=30, ha="right")
        plt.tight_layout()
        plt.show()

    def teacher_login(self):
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
        tk.Button(self.main_frame, text="View Results", command=self.view_results).pack(pady=5)
        tk.Button(self.main_frame, text="Reset Test Data", command=self.reset_data).pack(pady=5)
        tk.Button(self.main_frame, text="Back", command=self.build_welcome).pack(pady=10)

    def save_new_question(self):
        qtext = self.new_question_text.get().strip()
        opts = self.option_entry.get().strip().split(",")
        correct = self.correct_entry.get().strip()
        expl = self.explanation_entry.get().strip()
        global test_duration_minutes

        if not qtext or len(opts) != 4 or correct not in opts or not expl:
            messagebox.showerror("Error", "Please fill all fields correctly with 4 options, and correct answer must be one of the options.")
            return

        questions.append({
            "question": qtext,
            "options": [opt.strip() for opt in opts],
            "answer": correct,
            "explanation": expl
        })
        option_stats.append(defaultdict(int))

        try:
            test_duration_minutes = int(self.time_limit_entry.get())
        except Exception:
            test_duration_minutes = 0

        messagebox.showinfo("Success", "Question added successfully!")

        # Clear input fields
        self.new_question_text.delete(0, 'end')
        self.option_entry.delete(0, 'end')
        self.correct_entry.delete(0, 'end')
        self.explanation_entry.delete(0, 'end')
        self.time_limit_entry.delete(0, 'end')

    def view_results(self):
        self.clear_frame()
        tk.Label(self.main_frame, text="Student Scores", font=("Arial", 14)).pack(pady=10)

        if not student_scores:
            tk.Label(self.main_frame, text="No results yet.").pack()
        else:
            for student, score in student_scores.items():
                tk.Label(self.main_frame, text=f"{student}: {score} / {len(questions)}").pack(anchor="w")

        tk.Button(self.main_frame, text="Back", command=self.teacher_login).pack(pady=10)

    def reset_data(self):
        global student_scores, mistake_stats, option_stats
        student_scores.clear()
        mistake_stats.clear()
        option_stats = [defaultdict(int) for _ in questions]
        messagebox.showinfo("Reset", "All test data reset.")


if __name__ == "__main__":
    root = tk.Tk()
    app = EdumetricsApp(root)
    root.mainloop()
