import os

import yaml
from print_color import print

from utils.database import LOCAL_APP_DATA

os.mkdir(f"{LOCAL_APP_DATA}\\tobfd") if not os.path.exists(f"{LOCAL_APP_DATA}\\tobfd") else None
CONFIG_FILE = LOCAL_APP_DATA + "\\tobfd\\config.yaml"


def validate_and_merge_config(user_config: dict, default_config: dict) -> dict:
    for key, default_value in default_config.items():
        if key not in user_config:
            print(
                f"Missing key '{key}' in config.yaml. Adding default value: {default_value}",
                tag="Warning",
                tag_color="red",
                color="white",
            )
            user_config[key] = default_value
        else:
            # If the value is a dictionary, recurse
            if isinstance(default_value, dict):
                user_config[key] = validate_and_merge_config(user_config[key], default_value)

    return user_config


def load_config() -> dict:
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as file:
            try:
                config = yaml.safe_load(file)
                return validate_and_merge_config(config, load_default_config())
            except yaml.YAMLError:
                return load_default_config()
    else:
        try:
            with open(CONFIG_FILE, "w") as file:
                yaml.dump(load_default_config(), file)
        except:
            pass
        return load_default_config()


def load_default_config() -> dict:
    return {
        "app": {
            "theme": "darkly",
            "max_vocab_list_display": 10,
            "debug_mode": False,
            "show_credits": True,
        },
        "learning": {
            "show_correct_messagebox": False,
            "show_solution_after_wrong": True,
            "show_stats": True,
            "randomize_order": True,
            "max_wrong_attempts": 3,
            "learning_session_length": 0,
            "case_sensitive": False,
        },
    }
