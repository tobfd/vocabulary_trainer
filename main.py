import random
import tkinter
from tkinter import filedialog, messagebox
from tkinter.constants import MULTIPLE

import ttkbootstrap as tkk

from models import Vocabulary, VocabularyType
from utils import VocabularyDB

FONT = "Calibri 24"
db = VocabularyDB()
listbox: tkinter.Listbox | None = None
row_solution: tkk.StringVar | None = None
correct_answer = [""]
correct_count = 0
wrong_count = 0
learn_wrong = False
vocabulary_id = 0


def learn():
    global learn_wrong
    learn_window = tkk.Toplevel(title="Learning", topmost=True)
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
        if solution in correct_answer:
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


def remove_vocabulary():
    for index in reversed(listbox.curselection()):
        vocabulary = str(listbox.get(index))
        listbox.delete(index)
        db.delete_vocabulary(vocabulary.split("-"))
    listbox.config(height=listbox.size())


def set_true():
    global learn_wrong
    learn_wrong = True
    learn()


def add_vocabulary():
    english_word = english.get()
    german_word = german.get()
    if not english_word or not german_word:
        return messagebox.showerror("Error", "Please fill out all fields!")
    db.add_vocabulary(Vocabulary(english_word, german_word))
    listbox.insert(1, f"{english_word} - {german_word}")
    listbox.config(height=listbox.size())
    listbox.config(width=max(v.get_english_max_length() for v in db.get_all_vocabularies()))


def import_vocabulary():
    file_path = filedialog.askopenfilename(
        defaultextension=".txt", filetypes=[("Text files", "*.txt")]
    )
    if not file_path:
        return
    with open(file_path, encoding="utf-8") as file:
        text = file.read()
        for line in text.split("\n"):
            englisch, german = line.split(":")
            db.add_vocabulary(Vocabulary(englisch, german.strip()))


def create_vocabulary_window():
    vocabulary_window = tkk.Toplevel(title="Vocabularies")
    input_frame = tkk.Frame(vocabulary_window)
    title = tkk.Label(master=vocabulary_window, text="Vocabularies", font=FONT + " bold")
    title.pack(pady=10, padx=20)

    # Vocabulary List
    vocab_list = tkinter.Listbox(input_frame, font="Calibri 18", selectmode=MULTIPLE)
    global listbox
    vocabularies = db.get_all_vocabularies()
    try:
        max_width = max(v.get_english_max_length() for v in vocabularies)
    except ValueError:
        max_width = 18
    listbox = vocab_list
    for vocabulary in vocabularies:

        listbox.insert(vocabulary.id, f"{", ".join(vocabulary.english)} - {vocabulary.german}")

    listbox.pack(pady=20, padx=20)
    listbox.config(height=listbox.size())
    listbox.config(width=max_width)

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
    button_frame = tkk.Frame(input_frame)
    add_button = tkk.Button(button_frame, text="Add", command=add_vocabulary)
    remove_button = tkk.Button(button_frame, text="Remove", command=remove_vocabulary)

    add_button.pack(side="left", padx=10)
    remove_button.pack(side="right", padx=10)

    button_frame.pack(pady=20)

    input_frame.pack(pady=20, padx=20)


# window setup
window = tkk.Window(themename="darkly")
window.title("Vocabulary Trainer")
window.geometry("500x400")

# title
title_label = tkk.Label(master=window, text="Vocabulary Trainer", font=FONT + " bold")
title_label.pack(pady=10)

# buttons
button_frame = tkinter.Frame(window)
english = tkk.StringVar()
german = tkk.StringVar()
vocab_button = tkk.Button(button_frame, text="Vocabularies", command=create_vocabulary_window)
learn_button = tkk.Button(button_frame, text="Learn", command=learn)
wrong_vocabulary_learn_button = tkk.Button(
    button_frame, text="Learn wrong Vocabularies", command=set_true
)
tkk.Button(button_frame, text="Exit", command=lambda: window.quit()).pack(side="bottom", pady=20)
tkk.Button(button_frame, text="Import", command=import_vocabulary).pack(side="bottom", pady=20)
learn_button.pack(pady=10)
wrong_vocabulary_learn_button.pack()
vocab_button.pack(side="bottom", pady=20)

button_frame.pack(pady=20)

# run
window.mainloop()
