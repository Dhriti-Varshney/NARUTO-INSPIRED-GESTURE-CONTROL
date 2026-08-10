import numpy as np
import wave
import os

SAMPLE_RATE = 44100
DURATION = 1.2

t = np.linspace(
    0,
    DURATION,
    int(SAMPLE_RATE * DURATION),
    False
)

# Low-frequency rumble
rumble = np.sin(2 * np.pi * 55 * t)

# Additional frequencies
boom = (
    0.7 * rumble
    + 0.25 * np.sin(2 * np.pi * 90 * t)
    + 0.15 * np.sin(2 * np.pi * 140 * t)
)

# Random noise
noise = np.random.normal(0, 1, len(t))

# Make sound fade out
envelope = np.exp(-3.5 * t)

sound = (
    boom + 0.35 * noise
) * envelope

# Normalize
sound /= np.max(np.abs(sound))

sound *= 32767

sound = sound.astype(np.int16)

# Make assets folder if it doesn't exist
os.makedirs("assets", exist_ok=True)

# Create WAV file
with wave.open("assets/explosion.wav", "w") as wav:

    wav.setnchannels(1)
    wav.setsampwidth(2)
    wav.setframerate(SAMPLE_RATE)

    wav.writeframes(
        sound.tobytes()
    )

print("Explosion sound created successfully!")