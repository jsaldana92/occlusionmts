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

PARAMETER_FILE = "occlusion3-test-parameters.txt"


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
        f"{overflow_sessions_text}\n\n"
        "Delay time (s):\n"
        f"{values['delay_time_seconds']}\n"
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

    try:
        delay_time_seconds = float(get_value_after("Delay time"))
    except ValueError:
        raise ValueError(f"{PARAMETER_FILE} Delay time (s) must contain only a number.")

    if delay_time_seconds < 0:
        raise ValueError(f"{PARAMETER_FILE} Delay time (s) cannot be negative.")

    return {
        "stimulus_condition": stimulus_condition,
        "continuous_training": continuous_training_text == "TRUE",
        "session": session,
        "block": block,
        "passed": passed,
        "task_name": task_name,
        "overflow_sessions": overflow_sessions_text == "TRUE",
        "delay_time_seconds": delay_time_seconds,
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

BLOCK_TRIAL_COUNT = 18
MAX_BLOCKS = 112
DELAY_TIME_SECONDS = parameter_values["delay_time_seconds"]
DELAY_TIME_MS = int(DELAY_TIME_SECONDS * 1000)

SYMBOL_SEQUENCE = ["A", "Ψ", "木"]
CENTER_POSITION = (400, 300)

continue_after_criterion = parameter_values["continuous_training"]
overflow_sessions = parameter_values["overflow_sessions"]

criterion_met = parameter_values["passed"] == "YES"
criterion_blocks = None
criterion_accuracies = None
criterion_completion_type = None
criterion_popup_shown = False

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
            "time_out/loaded_ms",
            "delay_until_choice_recorded_ms"
        ])


# Set up display
white = (255, 255, 255)
black = (0, 0, 0)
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
        {"position": (150, 150), "row": "top", "blocked_for_first": False},
        {"position": (400, 150), "row": "top", "blocked_for_first": True},
        {"position": (650, 150), "row": "top", "blocked_for_first": False},
        {"position": (150, 300), "row": "middle", "blocked_for_first": False},
        {"position": (650, 300), "row": "middle", "blocked_for_first": False},
        {"position": (150, 450), "row": "bottom", "blocked_for_first": False},
        {"position": (400, 450), "row": "bottom", "blocked_for_first": True},
        {"position": (650, 450), "row": "bottom", "blocked_for_first": False},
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
    regular_trials = (
        ["No-Occlusion-DMTS"] * 2
        + ["Occlusion-Correct-DMTS"] * 2
        + ["Occlusion-Incorrect-DMTS"] * 2
    )

    loaded_post_pairs = [
        ["No-Occlusion-Loaded", "No-Occlusion-Post"],
        ["No-Occlusion-Loaded", "No-Occlusion-Post"],
        ["Occlusion-Correct-Loaded", "Occlusion-Correct-Post"],
        ["Occlusion-Correct-Loaded", "Occlusion-Correct-Post"],
        ["Occlusion-Incorrect-Loaded", "Occlusion-Incorrect-Post"],
        ["Occlusion-Incorrect-Loaded", "Occlusion-Incorrect-Post"],
    ]

    trial_chunks = [[trial] for trial in regular_trials] + loaded_post_pairs
    random.shuffle(trial_chunks)

    return [trial for chunk in trial_chunks for trial in chunk]

def get_match_trial_type(trial_type):
    if trial_type.startswith("No-Occlusion"):
        return "No-Occlusion"
    if trial_type.startswith("Occlusion-Correct"):
        return "Occlusion-Correct"
    if trial_type.startswith("Occlusion-Incorrect"):
        return "Occlusion-Incorrect"

    raise ValueError(f"Unknown trial type: {trial_type}")
        
def show_criterion_popup():
    global criterion_popup_shown

    if not criterion_met or criterion_blocks is None or criterion_popup_shown:
        return

    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.withdraw()

    message = (
        f"{monkey_name} has completed the maximum number of blocks "
        f"({criterion_blocks[0]}/{MAX_BLOCKS}) for {task_name}.\n\n"
        "Please notify Jhonatan, thanks! jsaldana92@gmail.com or 404-797-3812"
    )

    messagebox.showinfo("Phase Complete", message)
    criterion_popup_shown = True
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
    cursor.update(color=color, position=position)
    cursor.rect.clamp_ip(pygame.Rect((0, 0), screen_size))
    print(f"CURSOR ID: {id(cursor)}")

def cursor_collides_with_symbol(symbol_stimulus):
    surface = symbol_stimulus["surface"]
    rect = symbol_stimulus["rect"]# Create cursor
cursor = Box(size=(20, 20), position=(400, 300), color=(255, 0, 0), speed=3, circle=True)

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

def run_symbol_list_phase():
    symbol_stimuli = build_symbol_stimuli()
    target_index = 0

    reset_cursor(position=CENTER_POSITION, color=(255, 0, 0))
    cursor.update(color=(255, 0, 0))

    start_ticks = pygame.time.get_ticks()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q)
            ):
                quit_game()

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
                if i == target_index:
                    symbol_stimulus["selected"] = True
                    target_index += 1

                    if target_index >= len(symbol_stimuli):
                        return pygame.time.get_ticks() - start_ticks
                else:
                    reset_cursor(position=CENTER_POSITION, color=(255, 0, 0))
                    break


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

def display_delay_screen_ms(delay_ms):
    start_ticks = pygame.time.get_ticks()

    while pygame.time.get_ticks() - start_ticks < delay_ms:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q)
            ):
                quit_game()

        screen.fill((211, 211, 211))
        pygame.display.update()
        clock.tick(60)

    elapsed_ms = pygame.time.get_ticks() - start_ticks
    screen.fill(white)
    pygame.display.update()
    return elapsed_ms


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

def run_trial(trial_type, forced_sample=None, post_delay_ms=None):
    global total_trial, block, block_trial
    global current_size, growing

    reset_cursor(position=CENTER_POSITION, color=(255, 0, 0))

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

    if trial_type.endswith("-Loaded"):
        time_out_loaded_ms = run_symbol_list_phase()
    elif trial_type.endswith("-Post"):
        if post_delay_ms is None:
            raise ValueError(f"{trial_type} needs a loaded symbol-list time from the previous trial.")
        time_out_loaded_ms = display_delay_screen_ms(post_delay_ms)
    else:
        time_out_loaded_ms = display_delay_screen_ms(DELAY_TIME_MS)

    match_trial_type = get_match_trial_type(trial_type)
    correct_choice, delay_until_choice_recorded_ms, match_stimulus_selected, was_selected_stimulus_occluded = match_phase(
        sample_name,
        trial_type=match_trial_type
    )

    return (
        correct_choice,
        delay_until_choice_recorded_ms,
        sample_name,
        match_stimulus_selected,
        was_selected_stimulus_occluded,
        time_out_loaded_ms
    )

block_trial_types = generate_block_trials()
block_sample_order = generate_block_sample_order()

total_trial = 0
block = starting_block_number
block_trial = 0
pending_post_delay_ms = None


while True:
    trial_type = block_trial_types[block_trial]
    forced_sample = block_sample_order[block_trial]
    post_delay_ms = pending_post_delay_ms if trial_type.endswith("-Post") else None

    correct_choice, delay_until_choice_recorded_ms, sample_stimulus, match_stimulus_selected, was_selected_stimulus_occluded, time_out_loaded_ms = run_trial(
        trial_type,
        forced_sample=forced_sample,
        post_delay_ms=post_delay_ms
    )

    if trial_type.endswith("-Loaded"):
        pending_post_delay_ms = time_out_loaded_ms
    elif trial_type.endswith("-Post"):
        pending_post_delay_ms = None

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
            int(correct_choice),
            time_out_loaded_ms,
            delay_until_choice_recorded_ms
        ])

    session_should_increment_on_exit = True

    # Only check completion after the entire 18-trial block is completed.
    if block_trial >= BLOCK_TRIAL_COUNT:
        completed_block = block

        # Save the next block number as soon as the full block is completed.
        block += 1
        update_parameter_file(block=block)

        completed_112_blocks = completed_block >= MAX_BLOCKS

        if completed_112_blocks:
            criterion_met = True
            criterion_completion_type = "Blocks"
            criterion_blocks = (completed_block,)
            criterion_accuracies = None
            update_parameter_file(passed="YES")

            show_criterion_popup()
            quit_game()

        previous_block_sample_order = block_sample_order
        block_trial = 0
        pending_post_delay_ms = None
        block_trial_types = generate_block_trials()
        block_sample_order = generate_block_sample_order(previous_samples=previous_block_sample_order)

