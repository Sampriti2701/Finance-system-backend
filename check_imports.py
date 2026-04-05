try:
    from app.main import app
    print("Success: app.main imported correctly")
except Exception as e:
    import traceback
    traceback.print_exc()
