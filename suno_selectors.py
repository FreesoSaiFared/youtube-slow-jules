
class SunoSelectors:
    """
    Hardcoded selectors for Suno.com.
    Prioritizing aria-label and data-testid.
    """

    # Create Page URL
    CREATE_URL = "https://suno.com/create"

    # Main Description Input (Simple Mode)
    # Looking for a textarea that asks for song description
    DESCRIPTION_INPUT = "textarea[placeholder*='song description']"

    # Toggle Custom Mode
    CUSTOM_MODE_TOGGLE = "button[role='switch']"

    # Custom Mode Inputs
    LYRICS_INPUT = "textarea[data-testid='lyrics-input']"
    STYLE_INPUT = "textarea[data-testid='style-input']"
    TITLE_INPUT = "input[data-testid='title-input']"

    # Create Button
    CREATE_BUTTON = "button[data-testid='create-button']"

    # Login Verification
    # If this element exists, we are likely logged in
    PROFILE_ICON = "button[data-testid='profile-button']"

    # If this element exists, we are NOT logged in
    LOGIN_BUTTON = "button[data-testid='login-button']"
