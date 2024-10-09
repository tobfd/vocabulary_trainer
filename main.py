import random
import sys
import tkinter
from datetime import datetime
from tkinter import filedialog, messagebox
from tkinter.constants import MULTIPLE

import ttkbootstrap as tkk
from print_color import print
from ttkbootstrap.themes import standard

from models import Vocabulary, VocabularyType
from utils import StatisticsDB, VocabularyDB, load_config

config = load_config()
app = config["app"]
learning = config["learning"]
DEBUG_MODE = app["debug_mode"]


def debug(*args):
    if DEBUG_MODE:
        print(*args, color="white", tag_color="magenta", tag="DEBUG")


debug("Config:", *config.items())

THEME = app["theme"] if app["theme"] in standard.STANDARD_THEMES.keys() else "darkly"
MAX_VOCAB_LIST_DISPLAY = app["max_vocab_list_display"]
SHOW_CREDITS = app["show_credits"]
SHOW_STATS = learning["show_stats"]
SHOW_SOLUTION_AFTER_WRONG = learning["show_solution_after_wrong"]
SHOW_CORRECT_MESSAGEBOX = learning["show_correct_messagebox"]
RANDOMIZE_ORDER = learning["randomize_order"]
MAX_WRONG_ATTEMPTS = learning["max_wrong_attempts"] if learning["max_wrong_attempts"] >= 1 else 1
MAX_LEARNING_SESSION_LENGTH = learning["learning_session_length"]
CASE_SENSITIVE = learning["case_sensitive"]


FONT = "Calibri 24"
db = VocabularyDB()
stats_db = StatisticsDB()
vocabulary_listbox: tkinter.Listbox | None = None
row_solution: tkk.StringVar | None = None
correct_answer = [""]
correct_count = 0
wrong_count = 0
learn_wrong = False
vocabulary_id = 0
wrong_attempts = 1
learning_session_length = 0


def get_height(listbox: tkinter.Listbox = vocabulary_listbox):
    return listbox.size() if listbox.size() <= MAX_VOCAB_LIST_DISPLAY else MAX_VOCAB_LIST_DISPLAY


def center_window(
    window: tkk.Toplevel | tkk.Window, window_width: int = 400, window_height: int = 300
):
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()

    position_x = int((screen_width / 2) - (window_width / 2))
    position_y = int((screen_height / 2) - (window_height / 2))

    window.geometry(f"{window_width}x{window_height}+{position_x}+{position_y}")


def show_welcome_window():
    debug("Showing welcome window")
    welcome_window = tkk.Toplevel(title="Welcome", topmost=True)
    welcome_window.grab_set()
    welcome_window.focus_set()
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
    learn_window.grab_set()
    learn_window.focus_set()
    debug(f"Start {'wrong' if learn_wrong else 'normal'} learning session")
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
        if SHOW_STATS:
            messagebox.showinfo(
                "Stats", f"Correct Answers: {correct_count}\nWrong Answers: {wrong_count}"
            )

    def next_word():
        if vocabularies:
            for widget in learn_window.winfo_children():
                widget.destroy()
            vocabulary = (
                random.choice(vocabularies) if RANDOMIZE_ORDER else vocabularies[0]
            )  # Get a random vocabulary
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
            return show_stats()  # Show stats after all vocabularies are done

    def submit():
        learn_window.grab_set()
        solution = row_solution.get()
        debug(f"Input: {solution}, Correct: {correct_answer}")
        global correct_count, wrong_count, wrong_attempts, learning_session_length
        if (solution if CASE_SENSITIVE else solution.lower()) in [
            (answer if CASE_SENSITIVE else answer.lower()) for answer in correct_answer
        ]:
            correct_count += 1
            if learn_wrong:
                stats_db.update_stats("learned_wrong_vocabularies")
                db.update_is_wrong(vocabulary_id, False)
            else:
                stats_db.update_stats("correct_answers")
            if SHOW_CORRECT_MESSAGEBOX:
                messagebox.showinfo("Correct", "Correct answer!", parent=learn_window)
            row_solution.set("")
            wrong_attempts = 1
            learning_session_length += 1
            next_word()
        else:
            if wrong_attempts >= MAX_WRONG_ATTEMPTS:
                wrong_count += 1
                if not learn_wrong:
                    db.update_is_wrong(vocabulary_id, True)
                    stats_db.update_stats("wrong_answers")
                messagebox.showerror(
                    "Incorrect",
                    f"Wrong answer!{f", Correct answer: {", ".join(correct_answer)}" if SHOW_SOLUTION_AFTER_WRONG else ""}",
                    parent=learn_window,
                )
                row_solution.set("")
                wrong_attempts = 1
                learning_session_length += 1
                next_word()
            else:
                wrong_attempts += 1
        if MAX_LEARNING_SESSION_LENGTH != 0:
            if learning_session_length == MAX_LEARNING_SESSION_LENGTH:
                learning_session_length = 0
                return show_stats()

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
        debug(f"Successfully removed: {vocabulary}")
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
        return messagebox.showerror(
            "Error", "Please fill out all fields!", parent=vocabulary_listbox
        )
    vocabularies = db.get_all_vocabularies()
    vocabulary = Vocabulary(english_word, german_word)
    if vocabulary.exists(vocabularies):
        return messagebox.showerror(
            "Error", "This vocabulary already exists!", parent=vocabulary_listbox
        )
    db.add_vocabulary(vocabulary)
    stats_db.update_stats("manually_added_vocabularies")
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
            except ValueError as e:
                debug(f"Error {e} while splitting line: {line}")
                continue
            vocabulary = Vocabulary(english_vocabulary, german_vocabulary.strip())
            exists = vocabulary.exists(db.get_all_vocabularies())
            if not exists:
                db.add_vocabulary(vocabulary)
                vocabulary_listbox.insert(
                    1,
                    f"{", ".join([v.strip() for v in english_vocabulary.split(",")])} - {german_vocabulary.strip()}",
                )
                vocabulary_listbox.config(
                    height=get_height(vocabulary_listbox),
                    width=max(v.get_english_max_length() for v in db.get_all_vocabularies()),
                )
                stats_db.update_stats("imported_vocabularies")
            else:
                debug(f"Vocabulary already exists: {vocabulary}")


def show_stats_window():
    stats_window = tkk.Toplevel(title="Stats")
    center_window(stats_window, window_width=500)
    stats_window.grab_set()
    stats_window.focus_set()
    title = tkk.Label(master=stats_window, text="Stats", font=FONT + " bold")
    title.pack(pady=10, padx=20)
    stats = stats_db.get_statistics()
    stat_frame = tkk.Frame(stats_window)
    tkk.Label(stat_frame, text=f"Correct Answers: {stats[0]}", font="Calibri 16").pack(
        pady=5, fill="x"
    )
    tkk.Label(stat_frame, text=f"Wrong Answers: {stats[1]}", font="Calibri 16").pack(
        pady=5, fill="x"
    )
    tkk.Label(stat_frame, text=f"Learned Wrong Vocabularies: {stats[2]}", font="Calibri 16").pack(
        pady=5, fill="x"
    )
    tkk.Label(stat_frame, text=f"Imported Vocabularies: {stats[3]}", font="Calibri 16").pack(
        pady=5, fill="x"
    )
    tkk.Label(stat_frame, text=f"Manually added Vocabularies: {stats[4]}", font="Calibri 16").pack(
        pady=5, fill="x"
    )
    stat_frame.pack(pady=10, padx=20)


def create_vocabulary_window():
    vocabulary_window = tkk.Toplevel(title="Vocabularies")
    vocabulary_window.grab_set()
    vocabulary_window.focus_set()
    center_window(vocabulary_window, window_height=620, window_width=300)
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

    english_label = tkk.Label(input_frame, text="English:", font="Calibri 16")
    english_label.pack(pady=5, padx=20, anchor="w")

    english_entry = tkk.Entry(input_frame, textvariable=english)
    english_entry.pack(pady=5, padx=20, fill="x")

    german_label = tkk.Label(input_frame, text="German:", font="Calibri 16")
    german_label.pack(pady=5, padx=20, anchor="w")

    german_entry = tkk.Entry(input_frame, textvariable=german)
    german_entry.pack(pady=5, padx=20, fill="x")

    # Buttons
    frame = tkk.Frame(input_frame)

    add_button = tkk.Button(frame, text="Add", command=add_vocabulary, bootstyle="success")
    remove_button = tkk.Button(frame, text="Remove", command=remove_vocabulary, bootstyle="danger")
    vocabulary_window.bind("<Delete>", lambda _: remove_vocabulary())
    vocabulary_window.bind("<Return>", lambda _: add_vocabulary())

    import_button = tkk.Button(input_frame, text="Import", command=import_vocabulary, width=15)
    save_button = tkk.Button(input_frame, text="Save", command=save_vocabulary, width=15)

    frame.pack(side="top", pady=10)
    add_button.pack(side="left", padx=10)
    remove_button.pack(side="left", padx=10)

    import_button.pack(side="top", pady=10)
    save_button.pack(side="top", pady=10)

    frame.pack(pady=20)

    input_frame.pack(pady=20, padx=20)


# window setup
main_window = tkk.Window(themename=THEME, title="Vocabulary Trainer", iconphoto="img/logo.png")
center_window(main_window, window_width=400, window_height=450)
main_window.resizable(False, False)

# title
title_label = tkk.Label(master=main_window, text="Vocabulary Trainer", font=FONT + " bold")
title_label.pack(pady=10)

learn_frame = tkk.Frame(main_window)
vocabulary_frame = tkk.Frame(main_window)
exit_frame = tkk.Frame(main_window)
credit_frame = tkk.Frame(main_window)

credit = tkk.Label(
    master=credit_frame,
    text=f"Vocabulary Trainer © {datetime.now().year} by Tobias Schmitt",
    font="Calibri 12",
)
if SHOW_CREDITS:
    credit.pack(pady=10)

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
stats_button = tkk.Button(vocabulary_frame, text="Stats", command=show_stats_window, width=25)
exit_button = tkk.Button(exit_frame, text="Exit", command=lambda: main_window.quit(), width=25)

# pack buttons
learn_button.pack(pady=10, fill="x")
wrong_vocabulary_learn_button.pack(pady=10, fill="x")
vocab_button.pack(pady=10, fill="x")
stats_button.pack(pady=10, fill="x")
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
debug("Running main window")
main_window.mainloop()
