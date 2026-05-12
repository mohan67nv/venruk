def redirect_user(redirect_url: str) -> None:
    from flask import redirect

    redirect(redirect_url)
