# Screenshots and demo GIF

Run the app, then capture these views. Save images under `docs/img/`.

```bash
uv run streamlit run app/Home.py
```

1. **Chat with an example question.** Click an example in the sidebar, expand
   "Sources" and "How did the agent think?" so both panels are open.
   Save as `docs/img/chat.png`.
2. **Dashboard.** Open the Dashboard page and capture the table and the
   use-of-proceeds chart (hatched bars are unverified values).
   Save as `docs/img/dashboard.png`.
3. **Mobile width.** Narrow the browser window to about 400 px and capture the chat page.

Short demo GIF (about 20 seconds): click an example, open the sources panel, open the
agent steps panel, switch to the Dashboard. On macOS, record with the built-in
screenshot tool (Shift-Command-5) and convert with
`ffmpeg -i demo.mov -vf "fps=10,scale=900:-1" docs/img/demo.gif`.
Keep it under 5 MB.
