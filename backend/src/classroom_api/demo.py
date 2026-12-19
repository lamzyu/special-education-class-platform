"""Install the teaching examples without model calls or overwriting edits."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from classroom_api.seed import seed
from classroom_api.settings import Settings


def create_demo(db, settings):
    seed(db, settings)
    return "f41b8d86-3654-4896-a579-e9d4543a0518"


def main():
    settings = Settings()
    engine = create_engine(settings.database_url)
    with Session(engine) as db, db.begin():
        create_demo(db, settings)
    engine.dispose()
    print("教学示例已准备：http://127.0.0.1:5173/lessons")


if __name__ == "__main__":
    main()
