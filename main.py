import cv2
import mediapipe as mp
import numpy as np
import math
import random
import time
import pygame
import os


# ============================================================
# CONFIGURATION
# ============================================================

WINDOW_NAME = "POWER BALL - HAND GESTURE ENERGY SYSTEM"

CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720

MIN_BALL_RADIUS = 35
MAX_BALL_RADIUS = 190

CHARGE_DISTANCE_MIN = 120
CHARGE_DISTANCE_MAX = 520

PUSH_THRESHOLD = 0.045

PARTICLE_COUNT = 180
RING_COUNT = 5


# ============================================================
# INITIALIZATION
# ============================================================

pygame.mixer.init()

sound_path = os.path.join("assets", "explosion.wav")

if os.path.exists(sound_path):
    explosion_sound = pygame.mixer.Sound(sound_path)
else:
    explosion_sound = None


cap = cv2.VideoCapture(0)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)


# ============================================================
# MEDIAPIPE HAND TRACKING
# ============================================================

mp_hands = mp.solutions.hands

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.65,
    min_tracking_confidence=0.65
)


# ============================================================
# PARTICLE SYSTEM
# ============================================================

particles = []


def create_particle(cx, cy, power):

    angle = random.uniform(0, math.pi * 2)

    distance = random.uniform(30, max(50, power * 1.2))

    x = cx + math.cos(angle) * distance
    y = cy + math.sin(angle) * distance

    speed = random.uniform(1.5, 5.5)

    particle = {
        "x": x,
        "y": y,
        "vx": math.cos(angle) * speed,
        "vy": math.sin(angle) * speed,
        "life": random.uniform(0.4, 1.2),
        "size": random.randint(1, 4)
    }

    particles.append(particle)


def update_particles():

    for p in particles[:]:

        p["x"] += p["vx"]
        p["y"] += p["vy"]

        p["life"] -= 0.025

        p["vx"] *= 0.98
        p["vy"] *= 0.98

        if p["life"] <= 0:
            particles.remove(p)


def draw_particles(frame):

    for p in particles:

        alpha = max(0, min(1, p["life"]))

        radius = max(1, int(p["size"] * alpha))

        cv2.circle(
            frame,
            (int(p["x"]), int(p["y"])),
            radius,
            (255, 220, 120),
            -1
        )


# ============================================================
# FIRE PARTICLES
# ============================================================

fire_particles = []


def create_fire_particle(cx, cy, radius):

    angle = random.uniform(0, math.pi * 2)

    distance = random.uniform(radius * 0.75, radius * 1.15)

    x = cx + math.cos(angle) * distance
    y = cy + math.sin(angle) * distance

    fire_particles.append({
        "x": x,
        "y": y,
        "vx": random.uniform(-1.5, 1.5),
        "vy": random.uniform(-3.5, -0.5),
        "life": random.uniform(0.2, 0.7),
        "size": random.randint(2, 7)
    })


def update_fire_particles():

    for p in fire_particles[:]:

        p["x"] += p["vx"]
        p["y"] += p["vy"]

        p["vy"] += 0.05

        p["life"] -= 0.03

        if p["life"] <= 0:
            fire_particles.remove(p)


def draw_fire_particles(frame):

    for p in fire_particles:

        life = max(0, p["life"])

        if life > 0.5:
            color = (80, 200, 255)
        elif life > 0.25:
            color = (80, 150, 255)
        else:
            color = (40, 80, 255)

        cv2.circle(
            frame,
            (int(p["x"]), int(p["y"])),
            max(1, int(p["size"] * life)),
            color,
            -1
        )


# ============================================================
# GLOW EFFECT
# ============================================================

def create_glow(frame, cx, cy, radius, color):

    overlay = np.zeros_like(frame)

    cv2.circle(
        overlay,
        (int(cx), int(cy)),
        int(radius),
        color,
        -1
    )

    blur_size = max(15, int(radius * 0.6))

    if blur_size % 2 == 0:
        blur_size += 1

    overlay = cv2.GaussianBlur(
        overlay,
        (blur_size, blur_size),
        0
    )

    frame[:] = cv2.addWeighted(
        frame,
        1.0,
        overlay,
        0.55,
        0
    )


# ============================================================
# ENERGY COLOR
# ============================================================

def energy_color(power):

    # White → cyan → blue → purple → pink → red

    stops = [
        (255, 255, 255),
        (255, 255, 100),
        (255, 150, 40),
        (220, 60, 255),
        (150, 30, 255),
        (40, 40, 255)
    ]

    value = min(1.0, max(0.0, power / 100))

    scaled = value * (len(stops) - 1)

    index = int(scaled)

    if index >= len(stops) - 1:
        return stops[-1]

    fraction = scaled - index

    c1 = stops[index]
    c2 = stops[index + 1]

    return tuple(
        int(c1[i] * (1 - fraction) + c2[i] * fraction)
        for i in range(3)
    )


# ============================================================
# ENERGY RINGS
# ============================================================

def draw_energy_rings(frame, cx, cy, radius, power, frame_count):

    color = energy_color(power)

    for i in range(RING_COUNT):

        ring_radius = radius + 20 + i * 18

        angle = frame_count * (0.025 + i * 0.008)

        pts = []

        for j in range(80):

            theta = 2 * math.pi * j / 80

            wobble = math.sin(
                theta * 5 +
                angle +
                i
            ) * (5 + power * 0.04)

            r = ring_radius + wobble

            x = int(cx + math.cos(theta) * r)

            y = int(cy + math.sin(theta) * r * 0.35)

            pts.append((x, y))

        pts = np.array(pts, dtype=np.int32)

        cv2.polylines(
            frame,
            [pts],
            True,
            color,
            2
        )


# ============================================================
# POWER BALL
# ============================================================

def draw_power_ball(frame, cx, cy, radius, power, frame_count):

    color = energy_color(power)

    # Outer glow
    create_glow(
        frame,
        cx,
        cy,
        radius * 1.5,
        color
    )

    # Energy rings
    draw_energy_rings(
        frame,
        cx,
        cy,
        radius,
        power,
        frame_count
    )

    # Ball gradient-like layers

    for i in range(int(radius), 5, -5):

        ratio = i / radius

        layer_color = tuple(
            int(
                255 * (1 - ratio) +
                color[k] * ratio
            )
            for k in range(3)
        )

        cv2.circle(
            frame,
            (int(cx), int(cy)),
            i,
            layer_color,
            -1
        )

    # White-hot core
    cv2.circle(
        frame,
        (int(cx - radius * 0.25), int(cy - radius * 0.25)),
        int(radius * 0.30),
        (255, 255, 255),
        -1
    )

    # Rotating arcs

    for i in range(3):

        start = int(
            frame_count * (2 + i)
        ) % 360

        cv2.ellipse(
            frame,
            (int(cx), int(cy)),
            (int(radius * 1.1), int(radius * 0.55)),
            start,
            0,
            120,
            color,
            3
        )


# ============================================================
# EXPLOSION SYSTEM
# ============================================================

explosion_active = False
explosion_start = 0
explosion_x = 0
explosion_y = 0


explosion_particles = []


def start_explosion(x, y):

    global explosion_active
    global explosion_start
    global explosion_x
    global explosion_y

    explosion_active = True
    explosion_start = time.time()

    explosion_x = x
    explosion_y = y

    explosion_particles.clear()

    for _ in range(350):

        angle = random.uniform(0, math.pi * 2)

        speed = random.uniform(3, 15)

        explosion_particles.append({
            "x": x,
            "y": y,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": random.uniform(0.4, 1.8),
            "size": random.randint(2, 8)
        })

    if explosion_sound:
        explosion_sound.play()


def draw_explosion(frame):

    global explosion_active

    elapsed = time.time() - explosion_start

    if elapsed > 2.0:

        explosion_active = False

        return

    # Shockwave

    shock_radius = int(elapsed * 900)

    if shock_radius < 900:

        cv2.circle(
            frame,
            (int(explosion_x), int(explosion_y)),
            shock_radius,
            (255, 255, 255),
            4
        )

    # Flash

    if elapsed < 0.12:

        flash = np.ones_like(frame) * 255

        intensity = 1 - elapsed / 0.12

        frame[:] = cv2.addWeighted(
            frame,
            1 - intensity * 0.6,
            flash,
            intensity * 0.6,
            0
        )

    # Particles

    for p in explosion_particles:

        p["x"] += p["vx"]

        p["y"] += p["vy"]

        p["vy"] += 0.25

        p["vx"] *= 0.98

        p["life"] -= 0.025

        if p["life"] <= 0:
            continue

        if p["life"] > 0.8:
            color = (50, 220, 255)

        elif p["life"] > 0.4:
            color = (80, 120, 255)

        else:
            color = (180, 180, 180)

        cv2.circle(
            frame,
            (int(p["x"]), int(p["y"])),
            max(1, int(p["size"] * p["life"])),
            color,
            -1
        )

    # Smoke

    smoke_radius = int(40 + elapsed * 220)

    overlay = np.zeros_like(frame)

    cv2.circle(
        overlay,
        (int(explosion_x), int(explosion_y)),
        smoke_radius,
        (100, 100, 100),
        -1
    )

    overlay = cv2.GaussianBlur(
        overlay,
        (101, 101),
        0
    )

    frame[:] = cv2.addWeighted(
        frame,
        0.85,
        overlay,
        0.35,
        0
    )


# ============================================================
# HAND UTILITIES
# ============================================================

def get_hand_center(hand):

    wrist = hand.landmark[0]

    index = hand.landmark[5]

    pinky = hand.landmark[17]

    x = (wrist.x + index.x + pinky.x) / 3

    y = (wrist.y + index.y + pinky.y) / 3

    return x, y


def get_average_z(hand):

    z_values = [
        hand.landmark[0].z,
        hand.landmark[5].z,
        hand.landmark[9].z,
        hand.landmark[13].z,
        hand.landmark[17].z
    ]

    return sum(z_values) / len(z_values)


# ============================================================
# MAIN LOOP
# ============================================================

frame_count = 0

previous_z = None

charging = True

while True:

    ret, frame = cap.read()

    if not ret:
        break

    frame = cv2.flip(frame, 1)

    rgb = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    results = hands.process(rgb)

    update_particles()
    update_fire_particles()

    # ========================================================
    # EXPLOSION MODE
    # ========================================================

    if explosion_active:

        draw_explosion(frame)

        cv2.putText(
            frame,
            "POWER RELEASED!",
            (40, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.2,
            (255, 255, 255),
            3
        )

    # ========================================================
    # NORMAL POWER BALL MODE
    # ========================================================

    else:

        if results.multi_hand_landmarks and len(results.multi_hand_landmarks) >= 2:

            hand1 = results.multi_hand_landmarks[0]

            hand2 = results.multi_hand_landmarks[1]

            x1, y1 = get_hand_center(hand1)

            x2, y2 = get_hand_center(hand2)

            px1 = int(x1 * frame.shape[1])

            py1 = int(y1 * frame.shape[0])

            px2 = int(x2 * frame.shape[1])

            py2 = int(y2 * frame.shape[0])

            # Distance between hands

            distance = math.sqrt(
                (px2 - px1) ** 2 +
                (py2 - py1) ** 2
            )

            # Ball center

            cx = (px1 + px2) // 2

            cy = (py1 + py2) // 2

            # Normalize hand distance

            power = np.interp(
                distance,
                [
                    CHARGE_DISTANCE_MIN,
                    CHARGE_DISTANCE_MAX
                ],
                [0, 100]
            )

            power = float(
                np.clip(power, 0, 100)
            )

            radius = np.interp(
                power,
                [0, 100],
                [
                    MIN_BALL_RADIUS,
                    MAX_BALL_RADIUS
                ]
            )
            
            # ------------------------------------------------
            # PUSH DETECTION
            # ------------------------------------------------

            z1 = get_average_z(hand1)

            z2 = get_average_z(hand2)

            current_z = (z1 + z2) / 2

            push_detected = False

            if previous_z is not None:
                z_change = current_z - previous_z
                if z_change < -0.015 and power > 25:
                    push_detected = True

            previous_z = current_z

            # ------------------------------------------------
            # DRAW FIRE
            # ------------------------------------------------

            for _ in range(
                max(3, int(power / 8))
            ):

                create_fire_particle(
                    cx,
                    cy,
                    radius
                )

            update_fire_particles()

            # ------------------------------------------------
            # DRAW POWER BALL
            # ------------------------------------------------

            draw_power_ball(
                frame,
                cx,
                cy,
                radius,
                power,
                frame_count
            )

            draw_fire_particles(frame)

            # ------------------------------------------------
            # ENERGY PARTICLES
            # ------------------------------------------------

            for _ in range(
                max(1, int(power / 15))
            ):

                create_particle(
                    cx,
                    cy,
                    power
                )

            draw_particles(frame)

            # ------------------------------------------------
            # HAND CONNECTION LINES
            # ------------------------------------------------

            cv2.line(
                frame,
                (px1, py1),
                (px2, py2),
                energy_color(power),
                2
            )

            # ------------------------------------------------
            # UI
            # ------------------------------------------------

            cv2.putText(
                frame,
                f"POWER: {int(power)}%",
                (40, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                energy_color(power),
                3
            )

            cv2.putText(
                frame,
                "SPREAD HANDS = CHARGE",
                (40, 105),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                "PUSH FORWARD = RELEASE",
                (40, 135),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            # ------------------------------------------------
            # RELEASE
            # ------------------------------------------------

            if push_detected:

                start_explosion(
                    cx,
                    cy
                )

        else:

            previous_z = None

            cv2.putText(
                frame,
                "SHOW BOTH HANDS",
                (40, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                (255, 255, 255),
                3
            )

    # ========================================================
    # EXIT
    # ========================================================

    cv2.putText(
        frame,
        "Press Q to quit",
        (
            frame.shape[1] - 220,
            frame.shape[0] - 25
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (220, 220, 220),
        2
    )

    cv2.imshow(
        WINDOW_NAME,
        frame
    )

    frame_count += 1

    key = cv2.waitKey(1) & 0xFF

    if key == ord("q"):
        break


# ============================================================
# CLEANUP
# ============================================================

cap.release()

cv2.destroyAllWindows()

hands.close()

pygame.mixer.quit()