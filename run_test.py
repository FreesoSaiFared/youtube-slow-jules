import asyncio
from textual.widgets import Input
from tui import YouTubeSlowApp

async def main():
    app = YouTubeSlowApp()
    async with app.run_test() as pilot:
        url_input = pilot.app.query_one("#url_input", Input)
        url_input.value = "https://www.youtube.com/watch?v=7Jsl7JahstA"
        await pilot.click("#start_button")
        
        # Monitor the status label
        status_label = pilot.app.query_one("#status_label")
        for _ in range(60): # Check for 60 seconds
            if "Conversion complete" in status_label.render():
                break
            if "An error occurred" in status_label.render():
                break
            await asyncio.sleep(1)
        
        print(status_label.render())

if __name__ == "__main__":
    asyncio.run(main())