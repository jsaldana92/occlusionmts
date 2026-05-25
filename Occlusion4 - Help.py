import pygame
import time
import sys
import os
import random
import csv
from datetime import datetime
from Matts_Toolbox import Box, moveCursor, pellet

import tkinter as tk
from tkinter import messagebox

# Initialize Pygame
pygame.init()

PARAMETER_FILE = "occlusion4-help-parameters.txt"


def parameter_file_text(values):
    continuous_testing_text = "TRUE" if values["continuous_testing"] else "FALSE"
    overflow_sessions_text = "TRUE" if values["overflow_sessions"] else "FALSE"

    return (
        "Number of stimuli to be used, LOW (4) or HIGH (100): \n"
        f"{values['stimulus_condition']}\n\n"
        "Continuous testing (should the game close after criterion is reached), TRUE or FALSE?\n"
        f"{continuous_testing_text}\n\n"
        "Session\n"
        f"{values['session']}\n\n"
        "Block\n"
        f"{values['block']}\n\n"
        "Passed (YES = monkey has reached criterion; NO = monkey needs more testing)\n"
        f"{values['passed']}\n\n"
        "Task Name:\n"
        f"{values['task_name']}\n\n"
        "Overflow sessions (can more sessions be ran AFTER the subject reaches the passing criterion), TRUE or FALSE?\n"
        f"{overflow_sessions_text}\n"
    )

def write_parameter_file(values):
    with open(PARAMETER_FILE, "w") as f:
        f.write(parameter_file_text(values))

def read_parameter_file():
    if not os.path.exists(PARAMETER_FILE):
        print(f"ERROR: Required parameter file is missing: {PARAMETER_FILE}")
        print("Create this file before running the program.")
        sys.exit(1)

    with open(PARAMETER_FILE, "r") as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]

    def get_value_after(label_start):
        for i, line in enumerate(lines):
            if line.startswith(label_start):
                if i + 1 >= len(lines):
                    raise ValueError(f"{PARAMETER_FILE} is missing a value after: {label_start}")
                return lines[i + 1].strip()
        raise ValueError(f"{PARAMETER_FILE} is missing this setting: {label_start}")

    stimulus_condition = get_value_after("Number of stimuli to be used").upper()
    if stimulus_condition not in ("LOW", "HIGH"):
        raise ValueError(f"{PARAMETER_FILE} stimulus condition must be LOW or HIGH.")

    continuous_testing_text = get_value_after("Continuous testing").upper()
    if continuous_testing_text not in ("TRUE", "FALSE"):
        raise ValueError(f"{PARAMETER_FILE} continuous testing must be TRUE or FALSE.")

    try:
        session = int(get_value_after("Session"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} Session must contain only a whole number.")

    try:
        block = int(get_value_after("Block"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} Block must contain only a whole number.")

    passed = get_value_after("Passed").upper()
    if passed not in ("YES", "NO"):
        raise ValueError(f"{PARAMETER_FILE} Passed must be YES or NO.")

    task_name = get_value_after("Task Name")
    if not task_name:
        raise ValueError(f"{PARAMETER_FILE} Task Name cannot be blank.")

    overflow_sessions_text = get_value_after("Overflow sessions").upper()
    if overflow_sessions_text not in ("TRUE", "FALSE"):
        raise ValueError(f"{PARAMETER_FILE} Overflow sessions must be TRUE or FALSE.")

    return {
        "stimulus_condition": stimulus_condition,
        "continuous_testing": continuous_testing_text == "TRUE",
        "session": session,
        "block": block,
        "passed": passed,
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
    root.title("Phase Already Passed")
    root.resizable(False, False)
    root.attributes("-topmost", True)
    root.protocol("WM_DELETE_WINDOW", close_program)

    frame = tk.Frame(root, padx=24, pady=22)
    frame.pack()

    message = (
        f"This {monkey_name} has reached the passing criterion and needs to be updated.\n\n"
        "Please notify Jhonatan, jsaldana92@gmail.com or 404-797-3812."
    )

    label = tk.Label(frame, text=message, justify="center", wraplength=420)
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

stimulus_condition = parameter_values["stimulus_condition"]
STIMULUS_FOLDER = "low_stimuli_test" if stimulus_condition == "LOW" else "high_stimuli_test"

session_number = parameter_values["session"]
starting_block_number = parameter_values["block"]
session_should_increment_on_exit = False
session_already_incremented = False

BLOCK_TRIAL_COUNT = 20
MAX_BLOCKS = 100
continue_after_criterion = parameter_values["continuous_testing"]
overflow_sessions = parameter_values["overflow_sessions"]

criterion_met = parameter_values["passed"] == "YES"
criterion_blocks = None
criterion_completion_type = None
completion_popup_already_shown = False

# Oscillation parameters
question_min_size = 100
question_max_size = 125
current_size = question_min_size
size_speed = 0.8
growing = True


# Read monkey name
with open("monkey.txt", "r") as f:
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
if not os.path.isfile(csv_filename):
    with open(csv_filename, "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            "subject",
            "task_name",
            "session",
            "date",
            "total_trial",
            "block",
            "block_trial",
            "trial_type",
            "sample_stimulus",
            "match_stimulus_selected",
            "was_selected_stimulus_occluded?",
            "times_help_was_pressed",
            "correct_or_incorrect",
            "delay_until_choice_recorded_ms"
        ])

total_trial = 0
block = starting_block_number
block_trial = 0

def get_stimulus_names():
    images = sorted([img for img in os.listdir(STIMULUS_FOLDER) if img.endswith(".png")])
    if not images:
        raise FileNotFoundError(f"No valid stimuli found in {STIMULUS_FOLDER}.")
    return images

def would_create_three_in_a_row_across_blocks(previous_samples, sample_order):
    if not previous_samples or len(previous_samples) < 2 or not sample_order:
        return False

    return previous_samples[-1] == previous_samples[-2] == sample_order[0]


def generate_block_sample_order(previous_samples=None):
    images = get_stimulus_names()

    if stimulus_condition == "LOW":
        if len(images) != 4:
            raise ValueError("LOW condition must have exactly 4 stimuli.")

        while True:
            full_repeats = BLOCK_TRIAL_COUNT // len(images)
            remaining_trials = BLOCK_TRIAL_COUNT % len(images)
            sample_order = images * full_repeats + random.sample(images, remaining_trials)
            random.shuffle(sample_order)

            valid = True
            for i in range(len(sample_order) - 2):
                if sample_order[i] == sample_order[i + 1] == sample_order[i + 2]:
                    valid = False
                    break

            if valid and not would_create_three_in_a_row_across_blocks(previous_samples, sample_order):
                return sample_order

    if len(images) < 2 and BLOCK_TRIAL_COUNT > 2:
        raise ValueError("HIGH condition needs at least 2 stimuli to prevent the same sample more than twice in a row.")

    while True:
        sample_order = []
        while len(sample_order) < BLOCK_TRIAL_COUNT:
            available_images = images.copy()

            if len(sample_order) >= 2 and sample_order[-1] == sample_order[-2]:
                available_images = [img for img in available_images if img != sample_order[-1]]

            sample_order.append(random.choice(available_images))

        if not would_create_three_in_a_row_across_blocks(previous_samples, sample_order):
            return sample_order


# Trial type generation
def generate_block_trials():
    trial_types = (
        ["correct-1st"] * 5
        + ["correct-2nd"] * 5
        + ["correct-3rd"] * 5
        + ["correct-4th"] * 5
    )
    random.shuffle(trial_types)
    return trial_types

def get_correct_position_index(trial_type):
    if trial_type == "correct-1st":
        return 0
    if trial_type == "correct-2nd":
        return 1
    if trial_type == "correct-3rd":
        return 2
    if trial_type == "correct-4th":
        return 3

    raise ValueError(f"Unknown trial type: {trial_type}")

def show_criterion_popup():
    global completion_popup_already_shown

    if not criterion_met or criterion_blocks is None or completion_popup_already_shown:
        return

    root = tk.Tk()
    root.withdraw()

    message = (
        f"{monkey_name} has completed the maximum number of blocks "
        f"({criterion_blocks[0]}/{MAX_BLOCKS}) for {task_name}.\n\n"
        "Please notify Jhonatan, thanks! jsaldana92@gmail.com or 404-797-3812"
    )

    completion_popup_already_shown = True
    messagebox.showinfo("Phase Complete", message)
    root.destroy()

def quit_game():
    global session_already_incremented

    if continue_after_criterion and criterion_met:
        show_criterion_popup()

    if session_should_increment_on_exit and not session_already_incremented:
        update_parameter_file(session=session_number + 1)
        session_already_incremented = True

    pygame.quit()
    sys.exit()

block_trial_types = generate_block_trials()
block_sample_order = generate_block_sample_order()

# Set up display
white = (255, 255, 255)
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
screen_size = screen.get_size()
pygame.display.set_caption(task_name)
clock = pygame.time.Clock()

# Load sounds
sound_correct = pygame.mixer.Sound("correct.wav")
sound_incorrect = pygame.mixer.Sound("Incorrect.wav")

# Stimulus settings
stim_size = (100, 100)
stim_position = (400, 300)

CENTER_POSITION = (400, 300)
BOTTOM_CENTER_POSITION = (400, 525)

MATCH_POSITIONS = [
    (100, 450),  # far left
    (300, 450),  # middle left
    (500, 450),  # middle right
    (700, 450),  # far right
]

REVEAL_ORDER = [0, 1, 2, 3]  # far left, middle left, middle right, far right

HELP_BUTTON_SIZE = (150, 65)
HELP_BUTTON_POSITIONS = {
    "left": (100, 75),
    "right": (700, 75),
}
help_button_location_history = []

BASE_CURSOR_SPEED = 3
UP_SPEED_DIVISOR = 5  # Higher number = slower upward movement during matching only.
up_slow_frame_counter = 0

# Start button settings
start_button_size = (180, 75)
start_button_color = (211, 211, 211)
start_button_outline_color = (0, 0, 0)
start_button_text_color = (0, 0, 0)
start_button_font = pygame.font.SysFont(None, 42)

help_button_color = (180, 0, 255)
help_button_outline_color = (0, 0, 0)
help_button_text_color = (255, 255, 255)
help_button_font = pygame.font.SysFont(None, 38)

def draw_start_button():
    start_rect = pygame.Rect(0, 0, *start_button_size)
    start_rect.center = CENTER_POSITION
    pygame.draw.rect(screen, start_button_color, start_rect)
    pygame.draw.rect(screen, start_button_outline_color, start_rect, 3)
    start_text = start_button_font.render("START", True, start_button_text_color)
    start_text_rect = start_text.get_rect(center=start_rect.center)
    screen.blit(start_text, start_text_rect)
    return start_rect

def choose_help_button_location():
    possible_locations = ["left", "right"]

    if (
        len(help_button_location_history) >= 2
        and help_button_location_history[-1] == help_button_location_history[-2]
    ):
        chosen_location = "right" if help_button_location_history[-1] == "left" else "left"
    else:
        chosen_location = random.choice(possible_locations)

    help_button_location_history.append(chosen_location)

    if len(help_button_location_history) > 2:
        help_button_location_history.pop(0)

    return chosen_location

def draw_help_button(location_key):
    help_rect = pygame.Rect(0, 0, *HELP_BUTTON_SIZE)
    help_rect.center = HELP_BUTTON_POSITIONS[location_key]
    pygame.draw.rect(screen, help_button_color, help_rect)
    pygame.draw.rect(screen, help_button_outline_color, help_rect, 3)
    help_text = help_button_font.render("HELP", True, help_button_text_color)
    help_text_rect = help_text.get_rect(center=help_rect.center)
    screen.blit(help_text, help_text_rect)
    return help_rect

# Load image
question_image = pygame.image.load("question.png").convert_alpha()
question_image = pygame.transform.smoothscale(question_image, (125, 125))

# Cursor
def reset_cursor(position=(400, 300), color=(255, 0, 0)):
    cursor.mv2pos(position)
    cursor.update(color=color, position=position)
    cursor.rect.clamp_ip(pygame.Rect((0, 0), screen_size))

cursor = Box(size=(20, 20), position=(400, 300), color=(255, 0, 0), speed=BASE_CURSOR_SPEED, circle=True)

def move_cursor_for_match_phase():
    global up_slow_frame_counter

    keys = pygame.key.get_pressed()
    up_pressed = keys[pygame.K_UP] or keys[pygame.K_w]
    up_speed_divisor = max(1, int(UP_SPEED_DIVISOR))

    original_speed = cursor.speed
    cursor.speed = BASE_CURSOR_SPEED

    if up_pressed and up_speed_divisor > 1:
        up_slow_frame_counter += 1

        if up_slow_frame_counter % up_speed_divisor != 0:
            cursor.speed = original_speed
            return
    else:
        up_slow_frame_counter = 0

    moveCursor(cursor)
    cursor.speed = original_speed

def load_random_stimulus(exclude=None, forced_sample=None):
    folder = STIMULUS_FOLDER
    images = [img for img in os.listdir(folder) if img.endswith('.png')]
    if exclude:
        images = [img for img in images if img != exclude]
    if not images:
        raise FileNotFoundError(f"No valid stimuli found in {folder}.")

    chosen = forced_sample if forced_sample is not None else random.choice(images)

    if chosen not in images:
        raise FileNotFoundError(f"{chosen} was not found in {folder}.")

    image_path = os.path.join(folder, chosen)
    image = pygame.image.load(image_path).convert_alpha()
    return chosen, pygame.transform.smoothscale(image, stim_size)

def load_multiple_stimuli(sample_name, forced_correct_index=None):
    """Get 3 unique distractors and insert the sample image at the requested correct-match position."""
    folder = STIMULUS_FOLDER
    all_images = [img for img in os.listdir(folder) if img.endswith('.png') and img != sample_name]

    # Ensure enough unique distractors exist
    if len(set(all_images)) < 3:
        raise ValueError("Not enough unique distractor stimuli available.")

    # Select 3 unique incorrect matches
    incorrect_names = random.sample(all_images, 3)
    incorrect_surfaces = []
    for name in incorrect_names:
        image_path = os.path.join(folder, name)
        surface = pygame.image.load(image_path).convert_alpha()
        surface = pygame.transform.smoothscale(surface, stim_size)
        incorrect_surfaces.append(surface)

    # Load the correct match
    sample_surface = pygame.image.load(os.path.join(folder, sample_name)).convert_alpha()
    sample_surface = pygame.transform.smoothscale(sample_surface, stim_size)

    # Insert correct match at the forced position for balanced blocks.
    insert_index = forced_correct_index if forced_correct_index is not None else random.randint(0, 3)
    names = incorrect_names.copy()
    surfaces = incorrect_surfaces.copy()
    names.insert(insert_index, sample_name)
    surfaces.insert(insert_index, sample_surface)

    return names, surfaces, insert_index


def display_stimulus(image, rect, duration):
    start = time.time()
    while time.time() - start < duration:
        screen.fill(white)
        screen.blit(image, rect)
        pygame.display.update()
        clock.tick(60)
    screen.fill(white)
    pygame.display.update()
    time.sleep(0.05)

def display_iti(seconds):
    screen.fill(white)
    pygame.display.update()
    time.sleep(seconds)

def dispense_pellets(pellet_count):
    for _ in range(pellet_count):
        pellet()

def match_phase(sample_name, sample_surface, sample_rect, forced_correct_index):
    global current_size, growing

    names, images, correct_index = load_multiple_stimuli(
        sample_name,
        forced_correct_index=forced_correct_index
    )
    boxes = []
    revealed_indices = set()
    help_button_location = choose_help_button_location()
    help_press_count = 0
    help_pressed_after_correct_revealed = False

    for img, pos in zip(images, MATCH_POSITIONS):
        rect = img.get_rect(center=pos)
        boxes.append((img, rect))

    reset_cursor(position=CENTER_POSITION, color=(255, 0, 0))
    delay_start_time = time.time()
    selecting = True

    while selecting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q)
            ):
                quit_game()

        move_cursor_for_match_phase()
        screen.fill(white)

        # The sample remains visible during matching, but it is not selectable.
        screen.blit(sample_surface, sample_rect)

        for img, rect in boxes:
            screen.blit(img, rect)

        if growing:
            current_size += size_speed
            if current_size >= question_max_size:
                current_size = question_max_size
                growing = False
        else:
            current_size -= size_speed
            if current_size <= question_min_size:
                current_size = question_min_size
                growing = True

        animated_question = pygame.transform.smoothscale(
            question_image,
            (int(current_size), int(current_size))
        )

        for i, (img, rect) in enumerate(boxes):
            if i not in revealed_indices:
                question_rect = animated_question.get_rect(center=rect.center)
                screen.blit(animated_question, question_rect)

        help_rect = None
        if help_press_count < len(REVEAL_ORDER):
            help_rect = draw_help_button(help_button_location)

        cursor.draw(screen)
        pygame.display.update()
        clock.tick(60)

        if help_rect is not None and cursor.rect.colliderect(help_rect):
            if correct_index in revealed_indices:
                help_pressed_after_correct_revealed = True

            next_reveal_index = REVEAL_ORDER[help_press_count]
            revealed_indices.add(next_reveal_index)
            help_press_count += 1

            reset_cursor(position=CENTER_POSITION, color=(255, 0, 0))

            if help_press_count < len(REVEAL_ORDER):
                help_button_location = choose_help_button_location()

            continue

        for i, (img, rect) in enumerate(boxes):
            is_occluded = i not in revealed_indices

            if is_occluded:
                question_rect = animated_question.get_rect(center=rect.center)

                if not cursor.rect.colliderect(question_rect):
                    continue

                overlap_rect = cursor.rect.clip(question_rect)
                offset_x = overlap_rect.left - question_rect.left
                offset_y = overlap_rect.top - question_rect.top

                collision_found = False
                for x in range(overlap_rect.width):
                    for y in range(overlap_rect.height):
                        pixel = animated_question.get_at((offset_x + x, offset_y + y))
                        if pixel.a > 0:
                            collision_found = True
                            break
                    if collision_found:
                        break

            else:
                if not cursor.rect.colliderect(rect):
                    continue

                overlap_rect = cursor.rect.clip(rect)
                offset_x = overlap_rect.left - rect.left
                offset_y = overlap_rect.top - rect.top

                collision_found = False
                for x in range(overlap_rect.width):
                    for y in range(overlap_rect.height):
                        pixel = img.get_at((offset_x + x, offset_y + y))
                        if pixel.a > 0:
                            collision_found = True
                            break
                    if collision_found:
                        break

            if collision_found:
                selecting = False
                delay_until_choice_recorded_ms = int((time.time() - delay_start_time) * 1000)

                selected_index = i
                is_correct = (selected_index == correct_index)
                match_stimulus_selected = names[selected_index]
                was_selected_stimulus_occluded = "Yes" if is_occluded else "No"

                if is_correct:
                    unrevealed_indices = [
                        index for index in range(len(boxes))
                        if index not in revealed_indices
                    ]

                    correct_revealed_with_other_stimuli_occluded = (
                        not is_occluded
                        and len(unrevealed_indices) > 0
                    )

                    correct_is_last_occluded_box = (
                        is_occluded
                        and len(unrevealed_indices) == 1
                    )

                    all_match_stimuli_revealed = len(revealed_indices) == len(boxes)

                    if help_pressed_after_correct_revealed or all_match_stimuli_revealed:
                        pellet_count = 1
                    elif correct_revealed_with_other_stimuli_occluded or correct_is_last_occluded_box:
                        pellet_count = 3
                    else:
                        pellet_count = 1

                    sound_correct.play()
                    dispense_pellets(pellet_count)
                else:
                    sound_incorrect.play()

                display_iti(2 if is_correct else 15)
                return (
                    is_correct,
                    delay_until_choice_recorded_ms,
                    match_stimulus_selected,
                    was_selected_stimulus_occluded,
                    help_press_count
                )


def run_trial(forced_sample=None, forced_correct_index=None):
    global total_trial, block, block_trial
    global current_size, growing

    reset_cursor(position=BOTTOM_CENTER_POSITION, color=(255, 0, 0))
    sample_name, sample_surface = load_random_stimulus(forced_sample=forced_sample)
    sample_rect = sample_surface.get_rect(center=stim_position)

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

    display_stimulus(sample_surface, sample_rect, duration=2)

    correct_choice, delay_until_choice_recorded_ms, match_stimulus_selected, was_selected_stimulus_occluded, help_press_count = match_phase(
        sample_name,
        sample_surface,
        sample_rect,
        forced_correct_index
    )

    return (
        correct_choice,
        delay_until_choice_recorded_ms,
        sample_name,
        match_stimulus_selected,
        was_selected_stimulus_occluded,
        help_press_count
    )

while True:
    trial_type = block_trial_types[block_trial]
    forced_sample = block_sample_order[block_trial]
    forced_correct_index = get_correct_position_index(trial_type)

    correct_choice, delay_until_choice_recorded_ms, sample_stimulus, match_stimulus_selected, was_selected_stimulus_occluded, help_press_count = run_trial(
        forced_sample=forced_sample,
        forced_correct_index=forced_correct_index
    )

    total_trial += 1
    block_trial += 1

    # Write the completed trial before any block/criterion exit can happen.
    with open(csv_filename, "a", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            monkey_name,
            task_name,
            session_number,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            total_trial,
            block,
            block_trial,
            trial_type,
            sample_stimulus,
            match_stimulus_selected,
            was_selected_stimulus_occluded,
            help_press_count,
            int(correct_choice),
            delay_until_choice_recorded_ms
        ])

    session_should_increment_on_exit = True

    # Only check completion after the entire 20-trial block is completed.
    if block_trial >= BLOCK_TRIAL_COUNT:
        completed_block = block

        # Save the next block number as soon as the full block is completed.
        block += 1
        update_parameter_file(block=block)

        completed_100_blocks = completed_block >= MAX_BLOCKS

        if completed_100_blocks:
            criterion_met = True
            criterion_completion_type = "Blocks"
            criterion_blocks = (completed_block,)
            update_parameter_file(passed="YES")

            show_criterion_popup()
            quit_game()

        previous_block_sample_order = block_sample_order
        block_trial = 0
        block_trial_types = generate_block_trials()
        block_sample_order = generate_block_sample_order(previous_samples=previous_block_sample_order)
