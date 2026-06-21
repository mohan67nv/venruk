import os
import subprocess

# Secret leak
aws_secret_access_key = "AKIAIOSFODNN7EXAMPLE"
password = "my_super_secret_password_123!"
high_entropy = "Tq8Zl!vB9_nF#xK2mD5wP@jL4^cH7*rY1$sW6%gQ3+bV"

class UserDatabase:
    def __init__(self):
        self._connected = False

    def _unused_private_method(self):
        # Dead code
        print("I am never called")

    def get_user_by_id(self, user_id):
        # SQL Injection
        cursor = self._get_cursor()
        cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")
        return cursor.fetchone()

    def run_system_command(self, user_input):
        # Command injection
        os.system("ping -c 1 " + user_input)
        subprocess.Popen(user_input, shell=True)

    def very_complex_function(self, a, b, c):
        # Cyclomatic complexity should be > 10
        if a > b:
            if b > c:
                if c > 0:
                    for i in range(10):
                        if i % 2 == 0:
                            print(i)
                        else:
                            print("odd")
                            while True:
                                break
            elif a < c:
                try:
                    pass
                except Exception:
                    pass
        elif a == b:
            if (c > 0 and b > 0) or a > 0:
                pass
        return True

    def _get_cursor(self):
        pass

# Some code duplication
def duplicate_func_1():
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")

def duplicate_func_2():
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
    print("This is a duplicate")
