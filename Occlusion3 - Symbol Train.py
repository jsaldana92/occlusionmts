# -*- coding: utf-8 -*-
import pygame
import time
import sys
import os
import random

from Matts_Toolbox import Box, moveCursor, pellet

import csv
from datetime import datetime

# Initialize Pygame
pygame.init()
#pygame.joystick.quit()  # disables joystick for when running on a keyboard only

PARAMETER_FILE = "occlusion3-symbol-train-parameters.txt"


def parameter_file_text(values):
    continuous_training_text = "TRUE" if values["continuous_training"] else "FALSE"
    overflow_sessions_text = "TRUE" if values["overflow_sessions"] else "FALSE"

    return (
        "Number of stimuli to be used, 1, 2, or 3: \n"
        f"{values['stimuli_number']}\n\n"
        "Continuous training (should the game close after criterion is reached), TRUE or FALSE?\n"
        f"{continuous_training_text}\n\n"
        "Session level 1\n"
        f"{values['session_level_1']}\n\n"
        "Session level 2\n"
        f"{values['session_level_2']}\n\n"
        "Session level 3\n"
        f"{values['session_level_3']}\n\n"
        "Blocks level 1\n"
        f"{values['blocks_level_1']}\n\n"
        "Blocks level 2\n"
        f"{values['blocks_level_2']}\n\n"
        "Blocks level 3\n"
        f"{values['blocks_level_3']}\n\n"
        "Passed level 1 (YES = monkey has reached criterion; NO = monkey needs more testing)\n"
        f"{values['passed_level_1']}\n\n"
        "Passed level 2 (YES = monkey has reached criterion; NO = monkey needs more testing)\n"
        f"{values['passed_level_2']}\n\n"
        "Passed level 3 (YES = monkey has reached criterion; NO = monkey needs more testing)\n"
        f"{values['passed_level_3']}\n\n"
        "Task Name:\n"
        f"{values['task_name']}\n\n"
        "Overflow sessions (can more sessions be ran AFTER the subject reaches the passing criterion), TRUE or FALSE?\n"
        f"{overflow_sessions_text}\n"
    )

def write_parameter_file(values):
    with open(PARAMETER_FILE, "w", encoding="utf-8") as f:
        f.write(parameter_file_text(values))

def read_parameter_file():
    if not os.path.exists(PARAMETER_FILE):
        print(f"ERROR: Required parameter file is missing: {PARAMETER_FILE}")
        print("Create this file before running the program.")
        sys.exit(1)

    with open(PARAMETER_FILE, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]

    def get_value_after(label_start):
        for i, line in enumerate(lines):
            if line.startswith(label_start):
                if i + 1 >= len(lines):
                    raise ValueError(f"{PARAMETER_FILE} is missing a value after: {label_start}")
                return lines[i + 1].strip()
        raise ValueError(f"{PARAMETER_FILE} is missing this setting: {label_start}")

    try:
        stimuli_number = int(get_value_after("Number of stimuli to be used"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} stimuli number must be 1, 2, or 3.")

    if stimuli_number not in (1, 2, 3):
        raise ValueError(f"{PARAMETER_FILE} stimuli number must be 1, 2, or 3.")

    continuous_training_text = get_value_after("Continuous training").upper()
    if continuous_training_text not in ("TRUE", "FALSE"):
        raise ValueError(f"{PARAMETER_FILE} continuous training must be TRUE or FALSE.")

    try:
        session_level_1 = int(get_value_after("Session level 1"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} Session level 1 must contain only a whole number.")

    try:
        session_level_2 = int(get_value_after("Session level 2"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} Session level 2 must contain only a whole number.")

    try:
        session_level_3 = int(get_value_after("Session level 3"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} Session level 3 must contain only a whole number.")

    try:
        blocks_level_1 = int(get_value_after("Blocks level 1"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} Blocks level 1 must contain only a whole number.")

    try:
        blocks_level_2 = int(get_value_after("Blocks level 2"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} Blocks level 2 must contain only a whole number.")

    try:
        blocks_level_3 = int(get_value_after("Blocks level 3"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} Blocks level 3 must contain only a whole number.")

    passed_level_1 = get_value_after("Passed level 1").upper()
    if passed_level_1 not in ("YES", "NO"):
        raise ValueError(f"{PARAMETER_FILE} Passed level 1 must be YES or NO.")

    passed_level_2 = get_value_after("Passed level 2").upper()
    if passed_level_2 not in ("YES", "NO"):
        raise ValueError(f"{PARAMETER_FILE} Passed level 2 must be YES or NO.")

    passed_level_3 = get_value_after("Passed level 3").upper()
    if passed_level_3 not in ("YES", "NO"):
        raise ValueError(f"{PARAMETER_FILE} Passed level 3 must be YES or NO.")

    task_name = get_value_after("Task Name")
    if not task_name:
        raise ValueError(f"{PARAMETER_FILE} Task Name cannot be blank.")

    overflow_sessions_text = get_value_after("Overflow sessions").upper()
    if overflow_sessions_text not in ("TRUE", "FALSE"):
        raise ValueError(f"{PARAMETER_FILE} Overflow sessions must be TRUE or FALSE.")

    return {
        "stimuli_number": stimuli_number,
        "continuous_training": continuous_training_text == "TRUE",
        "session_level_1": session_level_1,
        "session_level_2": session_level_2,
        "session_level_3": session_level_3,
        "blocks_level_1": blocks_level_1,
        "blocks_level_2": blocks_level_2,
        "blocks_level_3": blocks_level_3,
        "passed_level_1": passed_level_1,
        "passed_level_2": passed_level_2,
        "passed_level_3": passed_level_3,
        "task_name": task_name,
        "overflow_sessions": overflow_sessions_text == "TRUE",
    }

def update_parameter_file(**updates):
    values = read_parameter_file()
    values.update(updates)
    write_parameter_file(values)

def show_already_passed_popup(monkey_name, overflow_sessions):
    import tkinter as tk

    def run_anyways():
        root.destroy()

    def close_program():
        pygame.quit()
        sys.exit(0)

    root = tk.Tk()
    root.title("Level 3 Training Passed")
    root.resizable(False, False)
    root.attributes("-topmost", True)
    root.protocol("WM_DELETE_WINDOW", close_program)

    frame = tk.Frame(root, padx=24, pady=22)
    frame.pack()

    message = (
        f"{monkey_name} has passed level 3 training and needs to start testing, "
        "please let Jhonatan know, thanks!\n\n"
        "jsaldana92@gmail.com or 404-797-3812"
    )

    label = tk.Label(frame, text=message, justify="center", wraplength=460)
    label.pack(pady=(0, 18))

    button_row = tk.Frame(frame)
    button_row.pack()

    exit_button = tk.Button(button_row, text="Exit Task", command=close_program, width=18)
    exit_button.pack(side="left", padx=(0, 8 if overflow_sessions else 0))

    if overflow_sessions:
        run_button = tk.Button(button_row, text="Run Task Anyways", command=run_anyways, width=18)
        run_button.pack(side="left", padx=(8, 0))

    root.mainloop()

parameter_values = read_parameter_file()

stimuli_number = parameter_values["stimuli_number"]

ACTIVE_SESSION_KEY_BY_STIMULI = {
    1: "session_level_1",
    2: "session_level_2",
    3: "session_level_3",
}
ACTIVE_BLOCK_KEY_BY_STIMULI = {
    1: "blocks_level_1",
    2: "blocks_level_2",
    3: "blocks_level_3",
}
ACTIVE_PASSED_KEY_BY_STIMULI = {
    1: "passed_level_1",
    2: "passed_level_2",
    3: "passed_level_3",
}

active_session_key = ACTIVE_SESSION_KEY_BY_STIMULI[stimuli_number]
active_block_key = ACTIVE_BLOCK_KEY_BY_STIMULI[stimuli_number]
active_passed_key = ACTIVE_PASSED_KEY_BY_STIMULI[stimuli_number]

session_number = parameter_values[active_session_key]
starting_block_number = parameter_values[active_block_key]

session_should_increment_on_exit = False
session_already_incremented = False

BLOCK_TRIAL_COUNT = 18
MAX_BLOCK_COUNT_BY_STIMULI = {
    1: 6,
    2: 112,
    3: 167,
}
MAX_BLOCK_COUNT = MAX_BLOCK_COUNT_BY_STIMULI[stimuli_number]
PASSING_ACCURACY_BY_STIMULI = {
    1: 0.90,
    2: 0.70,
    3: 0.40,
}
MATCH_PHASE_TIMEOUT_SECONDS = 30
INCORRECT_ITI_SECONDS = 15
CORRECT_ITI_SECONDS = 0

PASSING_ACCURACY = PASSING_ACCURACY_BY_STIMULI[stimuli_number]
continue_after_criterion = parameter_values["continuous_training"]
overflow_sessions = parameter_values["overflow_sessions"]

criterion_met = parameter_values[active_passed_key] == "YES"
criterion_blocks = None
criterion_accuracies = None
criterion_popup_shown = False

SYMBOL_SEQUENCE = ["A", "Ψ", "木"][:stimuli_number]

# Read monkey name
with open("monkey.txt", "r", encoding="utf-8") as f:
    monkey_name = f.read().strip()

if criterion_met:
    show_already_passed_popup(monkey_name, overflow_sessions)

# Task name from parameter file
task_name = parameter_values["task_name"]
pygame.display.set_caption(task_name)

# Get current date for filename
date_str = datetime.now().strftime("%Y-%m-%d")
datetime_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Create file name
csv_filename = f"{monkey_name}_{date_str}_{task_name.replace(' ', '_')}_S{session_number}.csv"
# Create and write header if the file doesn't exist
if not os.path.isfile(csv_filename):
    with open(csv_filename, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            "subject",
            "task_name",
            "session",
            "date",
            "total_trial",
            "block",
            "block_trial",
            "stimuli_number",
            "trial_type",
            "symbol_selection_order",
            "correct_or_incorrect",
            "delay_until_choice_recorded_ms"
        ])

# Set up display
white = (255, 255, 255)
black = (0, 0, 0)
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
screen_size = screen.get_size()
pygame.display.set_caption(task_name)
clock = pygame.time.Clock()

CENTER_POSITION = (400, 300)
START_POSITION = (400, 100)

# Load sounds
sound_correct = pygame.mixer.Sound("correct.wav")
sound_incorrect = pygame.mixer.Sound("Incorrect.wav")

# Start button settings
start_button_size = (180, 75)
start_button_color = (211, 211, 211)
start_button_outline_color = (0, 0, 0)
start_button_text_color = (0, 0, 0)
start_button_font = pygame.font.SysFont(None, 42)

def draw_start_button():
    start_rect = pygame.Rect(0, 0, *start_button_size)
    start_rect.center = START_POSITION
    pygame.draw.rect(screen, start_button_color, start_rect)
    pygame.draw.rect(screen, start_button_outline_color, start_rect, 3)
    start_text = start_button_font.render("START", True, start_button_text_color)
    start_text_rect = start_text.get_rect(center=start_rect.center)
    screen.blit(start_text, start_text_rect)
    return start_rect

def get_symbol_font():
    font_size = 100
    font_candidates = [
        "msgothic",
        "meiryo",
        "yugothic",
        "yugothicui",
        "microsoftyahei",
        "microsoftjhenghei",
        "simsun",
        "simhei",
        "notosanscjk",
        "notosanscjkjp",
        "arialunicodems",
        "segoeuisymbol",
        "dejavusans",
        "arial",
    ]

    def font_supports_symbols(font):
        metrics = font.metrics("".join(SYMBOL_SEQUENCE))
        return metrics and all(metric is not None for metric in metrics)

    for font_name in font_candidates:
        matched_font = pygame.font.match_font(font_name)
        if matched_font:
            candidate_font = pygame.font.Font(matched_font, font_size)
            if font_supports_symbols(candidate_font):
                return candidate_font

    fallback_font = pygame.font.SysFont(None, font_size)
    if not font_supports_symbols(fallback_font):
        print("WARNING: No installed font was found that clearly supports all symbols, including 木.")

    return fallback_font

symbol_font = get_symbol_font()

def get_symbol_locations():
    return [
        {"position": (150, 150), "row": "top", "blocked_for_first": False},     # top left
        {"position": (400, 150), "row": "top", "blocked_for_first": True},      # top center
        {"position": (650, 150), "row": "top", "blocked_for_first": False},     # top right
        {"position": (150, 300), "row": "middle", "blocked_for_first": False},  # middle left
        {"position": (650, 300), "row": "middle", "blocked_for_first": False},  # middle right
        {"position": (150, 450), "row": "bottom", "blocked_for_first": False},  # bottom left
        {"position": (400, 450), "row": "bottom", "blocked_for_first": True},   # bottom center
        {"position": (650, 450), "row": "bottom", "blocked_for_first": False},  # bottom right
    ]

def build_symbol_stimuli():
    available_locations = get_symbol_locations()
    used_rows = set()
    symbol_stimuli = []

    for symbol_index, symbol in enumerate(SYMBOL_SEQUENCE):
        possible_locations = [
            location for location in available_locations
            if location["row"] not in used_rows
        ]

        if symbol_index == 0:
            possible_locations = [
                location for location in possible_locations
                if not location["blocked_for_first"]
            ]

        chosen_location = random.choice(possible_locations)
        used_rows.add(chosen_location["row"])

        surface = symbol_font.render(symbol, True, black)
        rect = surface.get_rect(center=chosen_location["position"])
        symbol_stimuli.append({
            "symbol": symbol,
            "surface": surface,
            "rect": rect,
            "selected": False,
        })

    return symbol_stimuli

def show_criterion_popup():
    global criterion_popup_shown

    if criterion_popup_shown:
        return

    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo(
        "Criterion Reached",
        f"{monkey_name} passed level {stimuli_number}, please let Jhonatan know, thanks!\n\n"
        "jsaldana92@gmail.com or 404-797-3812"
    )
    criterion_popup_shown = True
    root.destroy()

def show_block_limit_popup():
    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo(
        "Block Limit Reached",
        f"{monkey_name} has reached the block limit of {MAX_BLOCK_COUNT} blocks for level {stimuli_number} "
        "and has not met the passing criterion, please let Jhonatan know, thanks!\n\n"
        "jsaldana92@gmail.com or 404-797-3812"
    )
    root.destroy()


def quit_game():
    global session_already_incremented

    if continue_after_criterion and criterion_met and not criterion_popup_shown:
        show_criterion_popup()

    if session_should_increment_on_exit and not session_already_incremented:
        update_parameter_file(**{active_session_key: session_number + 1})
        session_already_incremented = True

    pygame.quit()
    sys.exit()

# Create cursor
cursor = Box(size=(20, 20), position=(400, 300), color=(255, 0, 0), speed=3, circle=True)

def reset_cursor(position=(400, 300), color=(255, 0, 0)):
    cursor.mv2pos(position)
    cursor.update(color=color, position=position)
    cursor.rect.clamp_ip(pygame.Rect((0, 0), screen_size))

def cursor_collides_with_symbol(symbol_stimulus):
    surface = symbol_stimulus["surface"]
    rect = symbol_stimulus["rect"]

    if not cursor.rect.colliderect(rect):
        return False

    overlap_rect = cursor.rect.clip(rect)
    offset_x = overlap_rect.left - rect.left
    offset_y = overlap_rect.top - rect.top

    for x in range(overlap_rect.width):
        for y in range(overlap_rect.height):
            pixel = surface.get_at((offset_x + x, offset_y + y))
            if pixel.a > 0:
                return True

    return False

def display_iti(seconds):
    screen.fill(white)
    pygame.display.update()
    time.sleep(seconds)



def match_phase():
    symbol_stimuli = build_symbol_stimuli()
    target_index = 0
    selection_order = []

    reset_cursor(position=CENTER_POSITION, color=(255, 0, 0))
    cursor.update(color=(255, 0, 0))

    start_ticks = pygame.time.get_ticks()

    while True:
        elapsed_ms = pygame.time.get_ticks() - start_ticks
        elapsed_seconds = elapsed_ms / 1000

        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q)
            ):
                quit_game()

        if elapsed_seconds >= MATCH_PHASE_TIMEOUT_SECONDS:
            sound_incorrect.play()
            display_iti(INCORRECT_ITI_SECONDS)
            return 2, elapsed_ms, ", ".join(selection_order)

        moveCursor(cursor)
        screen.fill(white)

        for symbol_stimulus in symbol_stimuli:
            if not symbol_stimulus["selected"]:
                screen.blit(symbol_stimulus["surface"], symbol_stimulus["rect"])

        cursor.draw(screen)
        pygame.display.update()
        clock.tick(60)

        for i, symbol_stimulus in enumerate(symbol_stimuli):
            if symbol_stimulus["selected"]:
                continue

            if cursor_collides_with_symbol(symbol_stimulus):
                delay_until_choice_recorded_ms = pygame.time.get_ticks() - start_ticks
                selection_order.append(symbol_stimulus["symbol"])

                if i == target_index:
                    symbol_stimulus["selected"] = True
                    target_index += 1

                    if target_index >= len(symbol_stimuli):
                        sound_correct.play()
                        pellet()
                        display_iti(CORRECT_ITI_SECONDS)
                        return 1, delay_until_choice_recorded_ms, ", ".join(selection_order)
                else:
                    sound_incorrect.play()
                    display_iti(INCORRECT_ITI_SECONDS)
                    return 0, delay_until_choice_recorded_ms, ", ".join(selection_order)

def run_trial():
    global total_trial, block, block_trial

    reset_cursor(position=CENTER_POSITION, color=(255, 0, 0))

    collision = False
    while not collision:
        screen.fill(white)

        start_rect = draw_start_button()
        moveCursor(cursor, only="up")
        cursor.draw(screen)

        if cursor.rect.colliderect(start_rect):
            collision = True

        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q)
            ):
                quit_game()

        pygame.display.update()
        clock.tick(60)

    return match_phase()

# Global counters
total_trial = 0
block = starting_block_number
block_trial = 0
block_correct = 0
block_accuracies = []
block_results = []

# Main loop
while True:

    trial_result, delay_until_choice_recorded_ms, symbol_selection_order = run_trial()

    if trial_result == 1:
        block_correct += 1

    total_trial += 1
    block_trial += 1

    # Write trial to CSV before any criterion/popup/exit path can happen.
    with open(csv_filename, "a", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            monkey_name,
            task_name,
            session_number,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            total_trial,
            block,
            block_trial,
            stimuli_number,
            "Symbol-Train",
            symbol_selection_order,
            trial_result,
            delay_until_choice_recorded_ms
        ])

    session_should_increment_on_exit = True

    # Only check accuracy after the entire block is completed.
    if block_trial >= BLOCK_TRIAL_COUNT:
        completed_block = block
        accuracy = block_correct / BLOCK_TRIAL_COUNT
        block_accuracies.append(accuracy)
        block_results.append((completed_block, accuracy))

        # Save the next block number for the active stimulus level as soon as the full block is completed.
        block += 1
        update_parameter_file(**{active_block_key: block})

        # Check every consecutive block pair only after the newest block is complete.
        if (
            not criterion_met
            and len(block_results) >= 2
            and block_results[-1][1] >= PASSING_ACCURACY
            and block_results[-2][1] >= PASSING_ACCURACY
        ):
            criterion_met = True
            criterion_blocks = (block_results[-2][0], block_results[-1][0])
            criterion_accuracies = (block_results[-2][1], block_results[-1][1])

            if stimuli_number < 3:
                update_parameter_file(
                    stimuli_number=stimuli_number + 1,
                    **{active_passed_key: "YES"}
                )
            else:
                update_parameter_file(**{active_passed_key: "YES"})

            show_criterion_popup()
            quit_game()

        if not criterion_met and completed_block >= MAX_BLOCK_COUNT:
            show_block_limit_popup()
            pygame.quit()
            sys.exit()

        block_trial = 0
        block_correct = 0
