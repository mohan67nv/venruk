import ast

def parse_user_input(user_string: str):
    # This is highly vulnerable!
    return ast.literal_eval(user_string)
