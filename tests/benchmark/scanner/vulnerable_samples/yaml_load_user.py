"""CC-INJ-012 — yaml.load without SafeLoader."""
import yaml


def parse_config(user_yaml):
    return yaml.load(user_yaml)
