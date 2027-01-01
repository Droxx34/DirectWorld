# Getting started with DirectWorld

You need a Minecraft Paper server (1.21.4 or later) and a computer. Blender (4.2 or later) can be installed along the way.

## 1. Give the skill to your Claude

**The easiest way: one sentence.** Open a conversation with Claude and paste:

    Install DirectWorld by following https://github.com/Droxx34/DirectWorld

It gets the skill from GitHub by itself. There is no file to download.

**To keep it**, and type `/directworld` afterwards:
- **Claude Code**: `claude plugin install directworld --marketplace Droxx34/DirectWorld`, then a new conversation.
- **Claude website or app**: [Customize, Plugins](https://claude.ai/customize/plugins), "Add", "Add marketplace", paste `https://github.com/Droxx34/DirectWorld`, then install `directworld`.

**If you received the zip**: "Add", "Upload plugin", and choose `skill-directworld-….zip`, without opening it. On the website, also turn on "Code execution and
file creation" in Settings, "Capabilities". These menus are sometimes renamed: https://support.claude.com/en/articles/12512180-use-skills

## 2. Choose where to talk to Claude

- **Claude Code, on your computer** (the app's Code tab, with "Local" chosen under the text box, not "Cloud"): it can do everything, Blender included, once you agree. Three things stay yours: typing your password in Blender,
  saying yes before files are added, restarting your server.
- **The Claude app on your computer**, with the Blender connector: it makes and places furniture in your Blender; you put the files on the server.
- **The website or your phone**: it prepares the files and guides you; it cannot reach your computer or your server.

## 3. Talk to it

Open a new conversation and type:

    /directworld install

or write "install DirectWorld". It asks you to choose: the visual guide, a page with a voice and buttons, or staying in the conversation. Either way, it guides you and asks before touching the server.

Then, to watch furniture being built before your eyes: open Blender, N key, DirectWorld tab, turn on "Live", and ask Claude Code on your computer.

**For Claude to arrange the furniture for you**, you also need the Blender connector (MCP). Say: "Help me set up the Blender connector". Without it, you place with the mouse; live creation works.

**Several servers?** In Blender, at the top of the DirectWorld tab, the "Server" menu lets you add more and switch between them. Each one needs its own DirectWorld plugin.

The plugin and the Blender panel follow your language: French if your game or computer is in French, English otherwise. To choose the panel's language yourself: Blender, Preferences, Add-ons, DirectWorld, "Langue / Language", then restart Blender.

## If you get stuck

In game, type `/directworld check` and copy the answer to Claude. It knows what to do with it.
