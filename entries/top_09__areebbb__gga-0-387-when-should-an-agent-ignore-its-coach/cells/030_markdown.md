### Route one game to one controller

The exported `Agent` wraps the dispatcher with `StartStepAgent()` as its fallback. The diagnostic instead instantiates that fallback directly. This single line determines which policy the 127-turn result describes.