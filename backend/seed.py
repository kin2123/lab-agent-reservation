# -*- coding: utf-8 -*-
"""初始化数据：管理员/学生账号 + 8 间实验室 + 32 台设备（可重复执行，已存在则跳过）。

用法（在 backend 目录下执行）:
    .venv\\Scripts\\python.exe seed.py
"""
import re
import sys
from datetime import datetime

from app.database import Base, SessionLocal, engine
from app.models.user import User
from app.utils.password import hash_password

# 导入模型以触发建表
from app.models.lab import Lab  # noqa: F401
from app.models.equipment import Equipment  # noqa: F401
from app.models.reservation import Reservation  # noqa: F401


def init_users(db):
    for username, password, name, role in [
        ("admin", "123456", "管理员", "admin"),
        ("student", "123456", "张三", "student"),
    ]:
        if not db.query(User).filter(User.username == username).first():
            db.add(
                User(
                    username=username,
                    password=hash_password(password),
                    name=name,
                    role=role,
                    status=1,
                )
            )
            print("创建用户:", username, "/", password, role)
    db.commit()


def init_labs_and_equipment(db):
    # 读取课程 sql/seed_data.sql（MySQL 语法），适配 SQLite 后执行
    sql_path = __import__("pathlib").Path(__file__).resolve().parent / "sql" / "seed_data.sql"
    sql = sql_path.read_text(encoding="utf-8")
    now_dt = datetime.now()
    now = now_dt.strftime("%Y-%m-%d %H:%M:%S.%f")

    if db.query(Lab).count() == 0:
        # 1-3 号实验室为第 15 节示例中手动创建的实验室
        db.execute(
            Lab.__table__.insert(),
            [
                dict(id=1, name="计算机实验室", description="计算机实验室", img=None, location="综合实验楼201", capacity=30, open_time="08:00", close_time="18:00", status=1, create_time=now_dt, update_time=now_dt),
                dict(id=2, name="电子实验室", description="电子实验室", img=None, location="综合实验楼202", capacity=20, open_time="08:00", close_time="18:00", status=1, create_time=now_dt, update_time=now_dt),
                dict(id=3, name="物理实验室", description="物理实验室", img=None, location="综合实验楼203", capacity=20, open_time="08:00", close_time="18:00", status=1, create_time=now_dt, update_time=now_dt),
            ],
        )
        db.commit()
        print("创建实验室 1-3")

    if db.query(Lab).count() < 8:
        # 执行 labs 的 INSERT (id 4-8)
        labs_sql = sql.split("INSERT INTO equipments")[0]
        stmt = re.sub(r"NOW\(\)", f"'{now}'", labs_sql)
        conn = db.connection()
        conn.exec_driver_sql(stmt)
        db.commit()
        print("创建实验室 4-8")

    if db.query(Equipment).count() == 0:
        eq_sql = "INSERT INTO equipments" + sql.split("INSERT INTO equipments")[1]
        stmt = re.sub(r"NOW\(\)", f"'{now}'", eq_sql)
        conn = db.connection()
        conn.exec_driver_sql(stmt)
        db.commit()
        print("创建设备 32 台")

    print("实验室总数:", db.query(Lab).count(), "设备总数:", db.query(Equipment).count())


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        init_users(db)
        init_labs_and_equipment(db)
    finally:
        db.close()
    print("初始化完成")


if __name__ == "__main__":
    sys.exit(main())
