import random
import sys
import tkinter
from datetime import datetime
from tkinter import filedialog, messagebox
from tkinter.constants import MULTIPLE

import ttkbootstrap as tkk

from models import Vocabulary, VocabularyType
from utils import VocabularyDB

FONT = "Calibri 24"
db = VocabularyDB()
vocabulary_listbox: tkinter.Listbox | None = None
row_solution: tkk.StringVar | None = None
correct_answer = [""]
correct_count = 0
wrong_count = 0
learn_wrong = False
vocabulary_id = 0


def get_height(listbox: tkinter.Listbox = vocabulary_listbox):
    return listbox.size() if listbox.size() <= 10 else 10


def center_window(
    window: tkk.Toplevel | tkk.Window, window_width: int = 400, window_height: int = 300
):
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()

    position_x = int((screen_width / 2) - (window_width / 2))
    position_y = int((screen_height / 2) - (window_height / 2))

    window.geometry(f"{window_width}x{window_height}+{position_x}+{position_y}")


def show_welcome_window():
    welcome_window = tkk.Toplevel(title="Welcome", topmost=True)
    center_window(welcome_window, window_width=500, window_height=250)
    tkk.Label(welcome_window, text="Welcome to the Vocabulary Trainer!", font=FONT).pack(pady=20)
    tkk.Label(
        welcome_window,
        text="Instructions are available on the GitHub repository.\nHave fun learning!",
        font="Calibri 16",
    ).pack(pady=20)
    tkk.Button(welcome_window, text="Close", command=welcome_window.destroy).pack(pady=20)


def learn():
    global learn_wrong
    learn_window = tkk.Toplevel(title="Learning", topmost=True)
    center_window(learn_window)
    vocabularies = db.get_all_vocabularies(
        vocabulary_type=VocabularyType.Wrong if learn_wrong else VocabularyType.Normal
    )

    if not vocabularies:
        learn_window.destroy()
        messagebox.showerror(
            "No Vocabularies",
            (
                "You haven't added any vocabularies yet!"
                if not learn_wrong
                else "You don't have any wrong vocabulary!"
            ),
        )
        learn_wrong = False
        return

    global row_solution, correct_count, wrong_count
    correct_count = 0  # Reset stats
    wrong_count = 0

    def show_stats():
        learn_window.destroy()
        messagebox.showinfo(
            "Stats", f"Correct Answers: {correct_count}\nWrong Answers: {wrong_count}"
        )

    def next_word():
        if vocabularies:
            for widget in learn_window.winfo_children():
                widget.destroy()
            vocabulary = random.choice(vocabularies)  # Get a random vocabulary
            vocabularies.remove(vocabulary)  # Remove the vocabulary from the list
            global correct_answer, vocabulary_id
            correct_answer = vocabulary.english  # Correct answer
            tkk.Label(learn_window, text="Learn", font=FONT + " bold").pack(pady=10, padx=20)
            tkk.Label(
                learn_window, text=f"What is {vocabulary.german} in English?", font="Calibri 20"
            ).pack(pady=20, padx=20)
            solution_entry = tkk.Entry(learn_window, textvariable=row_solution)
            solution_entry.pack(pady=10)
            solution_entry.focus()
            vocabulary_id = vocabulary.id
            submit_button = tkk.Button(learn_window, text="Submit", command=submit)
            learn_window.bind("<Return>", lambda _: submit())
            submit_button.pack(pady=20)
        else:
            show_stats()  # Show stats after all vocabularies are done

    def submit():
        learn_window.grab_set()
        solution = row_solution.get()
        global correct_count, wrong_count
        if solution.lower() in [answer.lower() for answer in correct_answer]:
            correct_count += 1
            if learn_wrong:
                db.update_is_wrong(vocabulary_id, False)
            messagebox.showinfo("Correct", "Correct answer!")
        else:
            wrong_count += 1
            if not learn_wrong:
                db.update_is_wrong(vocabulary_id, True)
            messagebox.showerror("Incorrect", "Wrong answer!")
        row_solution.set("")
        next_word()  # Proceed to the next word

    row_solution = tkk.StringVar(learn_window)
    next_word()  # Start with the first word


def get_vocabulary(vocabulary: Vocabulary):
    vocabularies = db.get_all_vocabularies()
    en = vocabulary.english.split(", ")
    for v in vocabularies:
        if v.english == en and v.german == vocabulary.german:
            return v


def remove_vocabulary():
    for index in reversed(vocabulary_listbox.curselection()):
        vocabulary = str(vocabulary_listbox.get(index))
        vocabulary_listbox.delete(index)
        english_vocabulary, german_vocabulary = vocabulary.split(" - ")
        vocabulary = get_vocabulary(Vocabulary(english_vocabulary, german_vocabulary))
        db.delete_vocabulary(vocabulary)
    vocabulary_listbox.config(height=get_height(vocabulary_listbox))


def set_true():
    global learn_wrong
    learn_wrong = True
    learn()


def add_vocabulary():
    english_word = english.get()
    german_word = german.get()
    if not english_word or not german_word:
        return messagebox.showerror("Error", "Please fill out all fields!")
    vocabularies = db.get_all_vocabularies()
    vocabulary = Vocabulary(english_word, german_word)
    if vocabulary.exists(vocabularies):
        return messagebox.showerror("Error", "This vocabulary already exists!")
    db.add_vocabulary(vocabulary)
    vocabulary_listbox.insert(
        1, f"{", ".join([v.strip() for v in english_word.split(",")])} - {german_word.strip()}"
    )
    vocabulary_listbox.config(
        height=get_height(vocabulary_listbox),
        width=max(v.get_english_max_length() for v in db.get_all_vocabularies()),
    )
    english.set("")
    german.set("")


def save_vocabulary():
    if not db.get_all_vocabularies():
        return messagebox.showerror("Error", "There are no vocabularies to save!")
    file_path = filedialog.asksaveasfilename(
        defaultextension=".txt", filetypes=[("Text files", "*.txt")]
    )
    if not file_path:
        return
    with open(file_path, "w", encoding="utf-8") as file:
        for index, vocabulary in enumerate(db.get_all_vocabularies()):
            file.write(
                f"{"\n" if index != 0 else ""}{", ".join(vocabulary.english)}:{vocabulary.german}"
            )


def import_vocabulary():
    file_path = filedialog.askopenfilename(
        defaultextension=".txt", filetypes=[("Text files", "*.txt")]
    )
    if not file_path:
        return
    with open(file_path, encoding="utf-8") as file:
        text = file.read()
        for line in text.split("\n"):
            try:
                english_vocabulary, german_vocabulary = line.split(":")
            except ValueError:
                continue
            vocabulary = Vocabulary(english_vocabulary, german_vocabulary.strip())
            if not vocabulary.exists(db.get_all_vocabularies()):
                db.add_vocabulary(vocabulary)


def create_vocabulary_window():
    vocabulary_window = tkk.Toplevel(title="Vocabularies")
    center_window(vocabulary_window, window_height=500, window_width=300)
    input_frame = tkk.Frame(vocabulary_window)
    title = tkk.Label(master=vocabulary_window, text="Vocabularies", font=FONT + " bold")
    title.pack(pady=10, padx=20)

    # Vocabulary List
    vocab_list = tkinter.Listbox(input_frame, font="Calibri 18", selectmode=MULTIPLE)
    global vocabulary_listbox
    vocabularies = db.get_all_vocabularies()
    try:
        max_width = max(v.get_english_max_length() for v in vocabularies)
    except ValueError:
        max_width = 18
    vocabulary_listbox = vocab_list
    for vocabulary in vocabularies:

        vocabulary_listbox.insert(
            vocabulary.id, f"{", ".join(vocabulary.english)} - {vocabulary.german}"
        )

    vocabulary_listbox.pack(pady=20, padx=20)
    vocabulary_listbox.config(height=get_height(vocabulary_listbox), width=max_width)

    # Label for the English Entry
    english_label = tkk.Label(input_frame, text="English:", font="Calibri 16")
    english_label.pack(pady=5, padx=20, anchor="w")

    # Entry for English Word
    english_entry = tkk.Entry(input_frame, textvariable=english)
    english_entry.pack(pady=5, padx=20, fill="x")

    # Label for the German Entry
    german_label = tkk.Label(input_frame, text="German:", font="Calibri 16")
    german_label.pack(pady=5, padx=20, anchor="w")

    # Entry for German Word
    german_entry = tkk.Entry(input_frame, textvariable=german)
    german_entry.pack(pady=5, padx=20, fill="x")

    # Buttons
    frame = tkk.Frame(input_frame)
    add_button = tkk.Button(frame, text="Add", command=add_vocabulary)
    remove_button = tkk.Button(frame, text="Remove", command=remove_vocabulary)

    add_button.pack(side="left", padx=10)
    remove_button.pack(side="right", padx=10)

    frame.pack(pady=20)

    input_frame.pack(pady=20, padx=20)


# window setup
main_window = tkk.Window(themename="darkly", title="Vocabulary Trainer", iconphoto="img/logo.png")
center_window(main_window, window_width=500, window_height=500)
main_window.resizable(False, False)

# title
title_label = tkk.Label(master=main_window, text="Vocabulary Trainer", font=FONT + " bold")
title_label.pack(pady=10)

learn_frame = tkk.Frame(main_window)
vocabulary_frame = tkk.Frame(main_window)
exit_frame = tkk.Frame(main_window)
credit_frame = tkk.Frame(main_window)

tkk.Label(
    master=credit_frame,
    text=f"Vocabulary Trainer © {datetime.now().year} by Tobias Schmitt",
    font="Calibri 12",
).pack()

english = tkk.StringVar()
german = tkk.StringVar()

# main buttons
vocab_button = tkk.Button(
    vocabulary_frame, text="Vocabularies", command=create_vocabulary_window, width=25
)
learn_button = tkk.Button(learn_frame, text="Learn", command=learn, width=25)
main_window.bind("<Return>", lambda _: learn())
wrong_vocabulary_learn_button = tkk.Button(
    learn_frame, text="Learn wrong Vocabularies", command=set_true, width=25
)

# side buttons
import_button = tkk.Button(vocabulary_frame, text="Import", command=import_vocabulary, width=25)
save_button = tkk.Button(vocabulary_frame, text="Save", command=save_vocabulary, width=25)
exit_button = tkk.Button(exit_frame, text="Exit", command=lambda: main_window.quit(), width=25)

# pack buttons
learn_button.pack(pady=10, fill="x")
wrong_vocabulary_learn_button.pack(pady=10, fill="x")
vocab_button.pack(pady=10, fill="x")
import_button.pack(pady=10, fill="x")
save_button.pack(pady=10, fill="x")
exit_button.pack(pady=20, fill="x")

# pack frames
learn_frame.pack(pady=10)
vocabulary_frame.pack(pady=10)
exit_frame.pack(padx=10)
credit_frame.pack(padx=10, pady=20)


if len(sys.argv) > 1:
    # If an argument is passed, show the welcome window
    show_welcome_window()


# run
main_window.mainloop()
