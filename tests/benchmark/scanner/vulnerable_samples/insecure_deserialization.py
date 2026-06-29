import pickle


def load_data(blob: bytes) -> object:
    return pickle.loads(blob)
