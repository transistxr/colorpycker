import os
import yaml


class configManager:
    def __init__(self):
        for loc in (
            os.environ.get("COLORPYCKER_CONF"),
            os.path.expanduser("~/colorpycker"),
            "/etc/colorpycker",
            os.curdir,
        ):
            try:
                with open(os.path.join(loc, "colorpycker.conf")) as config_file:
                    self.yaml_data = yaml.safe_load(config_file)
            except (IOError, TypeError):
                pass

    def readConfig(self):
        return self.yaml_data


class WaylandTokenManager:
    """Manages persistence of Wayland ScreenCast portal restore tokens.

    Tokens are stored in ~/.config/colorpycker/wayland_token to allow
    re-establishing screen capture without re-prompting for permission.
    """

    def __init__(self):
        self._config_dir = os.path.expanduser("~/.config/colorpycker")
        self._token_file = os.path.join(self._config_dir, "wayland_token")

    def save_token(self, token: str) -> bool:
        """Save the restore token to disk.

        Args:
            token: The restore token from the ScreenCast portal.

        Returns:
            True if saved successfully, False otherwise.
        """
        try:
            os.makedirs(self._config_dir, exist_ok=True)
            with open(self._token_file, "w") as f:
                f.write(token)
            return True
        except (IOError, OSError):
            return False

    def load_token(self) -> str | None:
        """Load the saved restore token.

        Returns:
            The saved token, or None if not found or invalid.
        """
        try:
            with open(self._token_file, "r") as f:
                token = f.read().strip()
                return token if token else None
        except (IOError, OSError):
            return None

    def clear_token(self) -> None:
        """Remove the saved token file."""
        try:
            os.remove(self._token_file)
        except (IOError, OSError):
            pass