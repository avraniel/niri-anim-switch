# 🎬 Niri Animation Switcher

A beautiful GTK-based GUI application to easily switch and manage window animations for the [Niri Wayland compositor](https://github.com/YaLTeR/niri) with DMS Dank Material Shell support.

![Preview](screenshots/preview.png)<img width="1920" height="1080" alt="Screenshot from 2026-04-04 21-18-49" src="https://github.com/user-attachments/assets/11b6b908-1b52-43d9-a66a-46c412b377dd" />


## ✨ Features

- 🎨 **Visual Animation Management** - Browse and apply animations with a clean GUI
- 🖼️ **Live Previews** - See animations before applying (with GIF previews)
- 🔍 **Search & Filter** - Quickly find animations with real-time filtering
- ⌨️ **Keyboard Shortcuts** - Power user friendly with Ctrl+R, Ctrl+F, Ctrl+D, etc.
- 💾 **Automatic Backups** - Your config is backed up before any changes
- 🔄 **Niri Integration** - Automatically reloads niri config after changes
- 📦 **Built-in Repository Clone** - One-click clone of animation collection
- 🎯 **State Persistence** - Remembers your last selection and window position

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- GTK 3.0
- Niri Wayland compositor
- Git (for cloning animations)

### Installation

```bash
# Clone the repository
git clone https://github.com/avraniel/niri-anim-switcher.git
cd niri-anim-switcher

# Make it executable
chmod +x niri-anim-switcher.py

# Optional: Install to local bin
mkdir -p ~/.local/bin
cp niri-anim-switcher.py ~/.local/bin/niri-anim


###

✨ Credits
Animation Collection: A heartfelt thank you to Justin Garza (jgarza9788) for creating and maintaining the niri-animation-collection, which provides all the amazing animations this tool can switch between.

The niri Compositor: Huge thanks to Ivan Molodetskikh (YaLTeR) for building the incredible niri Wayland compositor that makes all of this possible.

DankMaterialShell (DMS): Thank you to the DankMaterialShell team for their work on the desktop shell that inspired and complements this project.

The Broader Community: Lastly, thanks to the developers of PyGObject and the open-source community for the tools that made building this GUI possible.
