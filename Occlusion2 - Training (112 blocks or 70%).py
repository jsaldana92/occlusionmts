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
#pygame.joystick.quit()  #disbles joystick for when running on a keyboard only

PARAMETER_FILE = "occlusion2train-parameters.txt"


def parameter_file_text(values):
    continuous_training_text = "TRUE" if values["continuous_training"] else "FALSE"
    overflow_sessions_text = "TRUE" if values["overflow_sessions"] else "FALSE"

    return (
        "Number of stimuli to be used, LOW (4) or HIGH (100): \n"
        f"{values['stimulus_condition']}\n\n"
        "Continuous training (should the game close after criterion is reached), TRUE or FALSE?\n"
        f"{continuous_training_text}\n\n"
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

    continuous_training_text = get_value_after("Continuous training").upper()
    if continuous_training_text not in ("TRUE", "FALSE"):
        raise ValueError(f"{PARAMETER_FILE} continuous training must be TRUE or FALSE.")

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
        "continuous_training": continuous_training_text == "TRUE",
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
STIMULUS_FOLDER = "low_stimuli_train" if stimulus_condition == "LOW" else "high_stimuli_train"

session_number = parameter_values["session"]
starting_block_number = parameter_values["block"]
session_should_increment_on_exit = False
session_already_incremented = False

BLOCK_TRIAL_COUNT = 18
DAILY_MAX_BLOCKS = 56
MAX_BLOCKS = 112
PASSING_ACCURACY = 0.7
continue_after_criterion = parameter_values["continuous_training"]
overflow_sessions = parameter_values["overflow_sessions"]

criterion_met = parameter_values["passed"] == "YES"
criterion_blocks = None
criterion_accuracies = None
criterion_completion_type = None
completion_popup_already_shown = False

# Oscillating size control for question mark
question_min_size = 100
question_max_size = 125
current_size = question_min_size
size_speed = 0.8  # Adjust for slower/faster oscillation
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
# Create and write header if the file doesn't exist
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
            "correct_or_incorrect",
            "delay_until_choice_recorded_ms"
        ])


# Set up display
white = (255, 255, 255)
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
screen_size = screen.get_size()  # Automatically use full screen size
pygame.display.set_caption(task_name)
clock = pygame.time.Clock()

# Load sounds
sound_correct = pygame.mixer.Sound("correct.wav")
sound_incorrect = pygame.mixer.Sound("Incorrect.wav")

# Stimulus settings
stim_size = (100, 100)
stim_position = (400, 100)

# Start button settings
start_button_size = (180, 75)
start_button_color = (211, 211, 211)
start_button_outline_color = (0, 0, 0)
start_button_text_color = (0, 0, 0)
start_button_font = pygame.font.SysFont(None, 42)

def draw_start_button():
    start_rect = pygame.Rect(0, 0, *start_button_size)
    start_rect.center = stim_position
    pygame.draw.rect(screen, start_button_color, start_rect)
    pygame.draw.rect(screen, start_button_outline_color, start_rect, 3)
    start_text = start_button_font.render("START", True, start_button_text_color)
    start_text_rect = start_text.get_rect(center=start_rect.center)
    screen.blit(start_text, start_text_rect)
    return start_rect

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


def generate_block_trials():
    import random

    trial_types = ["Occlusion-Incorrect"] * 6 + ["Occlusion-Correct"] * 6 + ["No-Occlusion"] * 6

    while True:
        random.shuffle(trial_types)
        # Check that no more than 2 occlusion types are back-to-back
        valid = True
        for i in range(len(trial_types) - 2):
            triplet = trial_types[i:i+3]
            if triplet.count("Occlusion-Incorrect") == 3 or triplet.count("Occlusion-Correct") == 3:
                valid = False
                break
        if valid:
            return trial_types
        
def show_criterion_popup():
    global completion_popup_already_shown

    if not criterion_met or criterion_completion_type is None or completion_popup_already_shown:
        return

    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.withdraw()

    if criterion_completion_type == "Accuracy" and criterion_blocks is not None and criterion_accuracies is not None:
        message = (
            f"{monkey_name} passed criterion.\n\n"
            f"{monkey_name} has reached the passing criterion in blocks: "
            f"{criterion_blocks[0]} ({criterion_accuracies[0] * 100:.1f}% correct) & "
            f"{criterion_blocks[1]} ({criterion_accuracies[1] * 100:.1f}% correct).\n\n"
            "Please notify Jhonatan, thanks! jsaldana92@gmail.com or 404-797-3812"
        )
    elif criterion_completion_type == "DayBlocks" and criterion_blocks is not None:
        message = (
            f"{monkey_name} reached max blocks for the day.\n\n"
            f"{monkey_name} has completed the maximum number of blocks for today "
            f"({criterion_blocks[0]}/{DAILY_MAX_BLOCKS}).\n\n"
            "Please notify Jhonatan, thanks! jsaldana92@gmail.com or 404-797-3812"
        )
    elif criterion_completion_type == "OverallBlocks" and criterion_blocks is not None:
        message = (
            f"{monkey_name} reached overall block maximum.\n\n"
            f"{monkey_name} has completed the maximum number of blocks overall "
            f"({criterion_blocks[0]}/{MAX_BLOCKS}) and has failed to pass.\n\n"
            "Please notify Jhonatan, thanks! jsaldana92@gmail.com or 404-797-3812"
        )
    else:
        raise ValueError(f"Unknown criterion completion type: {criterion_completion_type}")

    completion_popup_already_shown = True
    messagebox.showinfo("Phase Complete", message)
    root.destroy()

def quit_game():
    global session_already_incremented

    if criterion_met:
        show_criterion_popup()

    if session_should_increment_on_exit and not session_already_incremented:
        update_parameter_file(session=session_number + 1)
        session_already_incremented = True

    pygame.quit()
    sys.exit()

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
    image = pygame.transform.smoothscale(image, stim_size)
    return chosen, image

def load_multiple_stimuli(sample_name):
    """Get 3 unique distractors and insert the sample image randomly among them."""
    folder = STIMULUS_FOLDER
    all_images = [img for img in os.listdir(folder) if img.endswith('.png') and img != sample_name]

    # Ensure we have enough unique distractors
    if len(set(all_images)) < 3:
        raise ValueError("Not enough unique distractor stimuli available.")

    # Sample 3 unique incorrect stimuli
    incorrect_names = random.sample(all_images, 3)
    incorrect_surfaces = []
    for name in incorrect_names:
        image_path = os.path.join(folder, name)
        surface = pygame.image.load(image_path).convert_alpha()
        surface = pygame.transform.smoothscale(surface, stim_size)
        incorrect_surfaces.append(surface)

    # Load and scale the correct (sample) stimulus
    sample_surface = pygame.image.load(os.path.join(folder, sample_name)).convert_alpha()
    sample_surface = pygame.transform.smoothscale(sample_surface, stim_size)

    # Randomly insert the correct stimulus
    insert_index = random.randint(0, 3)
    names = incorrect_names.copy()
    surfaces = incorrect_surfaces.copy()

    names.insert(insert_index, sample_name)
    surfaces.insert(insert_index, sample_surface)

    return names, surfaces, insert_index

# Create cursor
cursor = Box(size=(20, 20), position=(400, 300), color=(255, 0, 0), speed=3, circle=True)

def reset_cursor(position=(400, 300), color=(255, 0, 0)):
    cursor.mv2pos(position)
    cursor.update(color=color, position=position)  # Re-apply color and position
    cursor.rect.clamp_ip(pygame.Rect((0, 0), screen_size))
    print(f"CURSOR ID: {id(cursor)}")


def display_stimulus(image, rect, duration):
    start = time.time()
    while time.time() - start < duration:
        screen.fill(white)
        screen.blit(image, rect)
        pygame.display.update()
        clock.tick(60)

    # Clean wipe to prevent ghosting
    screen.fill(white)
    pygame.display.update()
    time.sleep(0.05)

def display_iti(seconds):
    screen.fill(white)
    pygame.display.update()
    time.sleep(seconds)

def match_phase(sample_name, trial_type="No-Occlusion"):
    global current_size, growing

    names, images, correct_index = load_multiple_stimuli(sample_name)
    positions = [(150, 150), (650, 150), (150, 450), (650, 450)]
    boxes = []
    occlusion_boxes = []
    incorrect_indices = []

    for i, (img, pos) in enumerate(zip(images, positions)):
        rect = img.get_rect(center=pos)
        boxes.append((img, rect))

        if i != correct_index:
            incorrect_indices.append(i)

    if trial_type == "Occlusion-Correct":
        occlusion_boxes.append(boxes[correct_index][1])
    elif trial_type == "Occlusion-Incorrect":
        chosen_incorrect = random.choice(incorrect_indices)
        occlusion_boxes.append(boxes[chosen_incorrect][1])

    print(f"CURSOR ID: {id(cursor)}")

    reset_cursor(position=(400, 300), color=(255, 0, 0))
    cursor.update(color=(255, 0, 0))
    screen.fill(white)
    pygame.display.update()

    delay_start_time = time.time()
    selecting = True

    while selecting:

        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q)
            ):
                quit_game()

        moved = moveCursor(cursor)
        screen.fill(white)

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

        for occ_rect in occlusion_boxes:
            animated_question = pygame.transform.smoothscale(
                pygame.image.load("question.png").convert_alpha(),
                (int(current_size), int(current_size))
            )
            question_rect = animated_question.get_rect(center=occ_rect.center)
            screen.blit(animated_question, question_rect)

        cursor.draw(screen)
        pygame.display.update()
        clock.tick(60)

        for i, (img, rect) in enumerate(boxes):
            if cursor.rect.colliderect(rect):
                occluded = any(rect.colliderect(occ_rect) for occ_rect in occlusion_boxes)

                if occluded:
                    animated_question = pygame.transform.smoothscale(
                        pygame.image.load("question.png").convert_alpha(),
                        (int(current_size), int(current_size))
                    )
                    question_rect = animated_question.get_rect(center=rect.center)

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
                    was_selected_stimulus_occluded = "Yes" if occluded else "No"

                    if is_correct:
                        sound_correct.play()
                        pellet()
                    else:
                        sound_incorrect.play()

                    if trial_type != "No-Occlusion":
                        start = time.time()
                        while time.time() - start < 1:
                            screen.fill(white)
                            for img, r in boxes:
                                screen.blit(img, r)
                            cursor.draw(screen)
                            pygame.display.update()
                            clock.tick(60)

                    display_iti(2 if is_correct else 15)
                    return is_correct, delay_until_choice_recorded_ms, match_stimulus_selected, was_selected_stimulus_occluded


def run_trial(trial_type, forced_sample=None):
    global total_trial, block, block_trial
    global current_size, growing

    reset_cursor(position=(400, 300), color=(255, 0, 0))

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

    correct_choice, delay_until_choice_recorded_ms, match_stimulus_selected, was_selected_stimulus_occluded = match_phase(sample_name, trial_type=trial_type)

    return correct_choice, delay_until_choice_recorded_ms, sample_name, match_stimulus_selected, was_selected_stimulus_occluded

block_trial_types = generate_block_trials()
block_sample_order = generate_block_sample_order()

total_trial = 0
block = starting_block_number
block_trial = 0
daily_blocks_completed = 0
occlusion_block_correct = 0
occlusion_block_total = 0
block_results = []


while True:
    trial_type = block_trial_types[block_trial]
    forced_sample = block_sample_order[block_trial]
    correct_choice, delay_until_choice_recorded_ms, sample_stimulus, match_stimulus_selected, was_selected_stimulus_occluded = run_trial(
        trial_type,
        forced_sample=forced_sample
    )

    total_trial += 1
    block_trial += 1

    if trial_type in ["Occlusion-Correct", "Occlusion-Incorrect"]:
        occlusion_block_total += 1
        if correct_choice:
            occlusion_block_correct += 1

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
            int(correct_choice),
            delay_until_choice_recorded_ms
        ])

    session_should_increment_on_exit = True

    # Only check accuracy after the entire block is completed.
    if block_trial >= BLOCK_TRIAL_COUNT:
        completed_block = block
        accuracy = occlusion_block_correct / occlusion_block_total if occlusion_block_total > 0 else 0
        block_results.append((completed_block, accuracy))
        daily_blocks_completed += 1

        # Save the next block number as soon as the full block is completed.
        block += 1
        update_parameter_file(block=block)

        completed_two_70 = (
            len(block_results) >= 2
            and block_results[-1][1] >= PASSING_ACCURACY
            and block_results[-2][1] >= PASSING_ACCURACY
        )

        completed_112_blocks = completed_block >= MAX_BLOCKS
        completed_56_day_blocks = daily_blocks_completed >= DAILY_MAX_BLOCKS

        if not criterion_met and completed_two_70:
            criterion_met = True
            criterion_completion_type = "Accuracy"
            criterion_blocks = (block_results[-2][0], block_results[-1][0])
            criterion_accuracies = (block_results[-2][1], block_results[-1][1])
            update_parameter_file(passed="YES")

            if not continue_after_criterion:
                quit_game()

        if completed_112_blocks:
            if not criterion_met:
                criterion_met = True
                criterion_completion_type = "OverallBlocks"
                criterion_blocks = (completed_block,)
                criterion_accuracies = None
                update_parameter_file(passed="YES")

            quit_game()

        if completed_56_day_blocks:
            if not criterion_met:
                criterion_met = True
                criterion_completion_type = "DayBlocks"
                criterion_blocks = (daily_blocks_completed,)
                criterion_accuracies = None

            quit_game()

        previous_block_sample_order = block_sample_order
        block_trial = 0
        occlusion_block_correct = 0
        occlusion_block_total = 0
        block_trial_types = generate_block_trials()
        block_sample_order = generate_block_sample_order(previous_samples=previous_block_sample_order)

