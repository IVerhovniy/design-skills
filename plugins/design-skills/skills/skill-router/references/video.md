# Which video skill to take

- Nothing attached and the request does not say what the source is: ask one question, «Есть запись экрана, рабочая сборка в симуляторе или только макеты?», and stop.
- Mockups, Figma screens or no working build; music, transitions, titles wanted: feature-motion.
- A working iOS build and the goal is to show how it really behaves: showtime alone. It needs a Mac with Xcode; from a cloud chat, only through the shell on the user's Mac.
- A ready screen recording: telegram-style-video. Works in the chat.
- Moving camera on a showtime video: telegram-style-video takes the showtime capture as its input.
- Real behavior inside a promo: showtime records the clip, feature-motion places it on the phone screen as footage in its original resolution.
- Text on the screen of a real app (showtime, telegram-style-video) is the app's own: god-writer does not touch it.

Last step, whichever skill made the video: `feature-motion/kit/deliver.py`. The rule and its reasons are in feature-motion §7.6. Skip it only when the user asks for another format or for the original file.
