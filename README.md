# GummyScreen

A PlatformIO-compatible fork of [GuppyScreen](https://github.com/ballaswag/guppyscreen) specifically adapted for the Artillery M1 3D printer.
(hence the GuMMy)

## Overview

GummyScreen is a fork of the original GuppyScreen project, modified to be buildable and usable with PlatformIO. The primary target for this fork is the Artillery M1 printer, making it easier for users to build and deploy the firmware using the PlatformIO ecosystem.

At this point - it's really more of a WiP than anything else...

## Features

- PlatformIO-compatible build system
- Optimized for Artillery M1 printer
- Maintains all original GuppyScreen functionality
- Easy integration with PlatformIO development environment

## Installation

1. Make sure you have PlatformIO installed in your development environment
2. Clone this repository:
   ```bash
   git clone https://github.com/pijalu/gummyscreen.git
   cd gummyscreen
   ```
3. Install dependencies using PlatformIO
4. Build the project:
   ```bash
   pio run
   ```

## Configuration

The project can be configured through the `platformio.ini` file. Make sure your board settings match your Artillery M1 hardware specifications.

## Usage

After successful build, upload the firmware to your Artillery M1 printer using PlatformIO:
```bash
pio run --target upload
```

## Credits

This project is a fork of [GuppyScreen](https://github.com/ballaswag/guppyscreen). All original functionality and code is attributed to the original authors.

## License

GPLv3