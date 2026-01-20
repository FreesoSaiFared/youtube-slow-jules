from textual.app import App, ComposeResult
from textual.containers import Container
from textual.widgets import Button, Header, Footer, Static, Input, ProgressBar
from youtube_slow import YouTubeDownloader
import asyncio

class YouTubeSlowApp(App):
    """A Textual app to download and slow down YouTube videos."""

    CSS_PATH = "tui.css"

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()
        yield Footer()
        yield Container(
            Static("YouTube URL:", classes="label"),
            Input(placeholder="Enter a YouTube URL or search query", id="url_input"),
            Button("Download and Slow", id="start_button", variant="primary"),
            ProgressBar(id="download_progress", total=100, show_eta=False),
            Static("Conversion Progress:", classes="label"),
            ProgressBar(id="conversion_progress", total=100, show_eta=False),
            Static(id="status_label"),
            Static(id="playlist_status_label")
        )

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Event handler called when the button is pressed."""
        if event.button.id == "start_button":
            url_input = self.query_one("#url_input", Input)
            url = url_input.value
            if url:
                self.query_one("#status_label", Static).update("")
                self.query_one("#playlist_status_label", Static).update("")
                self.query_one("#download_progress", ProgressBar).progress = 0
                self.query_one("#conversion_progress", ProgressBar).progress = 0
                
                downloader = YouTubeDownloader()
                
                @downloader.on('progress')
                def on_progress(progress):
                    self.query_one("#download_progress", ProgressBar).progress = progress * 100

                @downloader.on('download_complete')
                def on_download_complete(filename):
                    self.query_one("#status_label", Static).update(f"Download complete. Starting conversion...")

                @downloader.on('conversion_progress')
                def on_conversion_progress(progress):
                    self.query_one("#conversion_progress", ProgressBar).progress = progress * 100

                @downloader.on('conversion_start')
                def on_conversion_start():
                    self.query_one("#status_label", Static).update("Converting...")

                @downloader.on('conversion_end')
                def on_conversion_end(filepath):
                    self.query_one("#status_label", Static).update(f"Conversion complete! File saved at: {filepath}")

                @downloader.on('error')
                def on_error(error):
                    self.query_one("#status_label", Static).update(f"An error occurred: {error}")
                
                @downloader.on('playlist_progress')
                def on_playlist_progress(current, total):
                    self.query_one("#playlist_status_label", Static).update(f"Processing video {current} of {total}")

                asyncio.create_task(downloader.process_url(url))


if __name__ == "__main__":
    app = YouTubeSlowApp()
    app.run()
