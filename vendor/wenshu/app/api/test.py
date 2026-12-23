from contextlib import contextmanager


@contextmanager
def liftspan(url:str):
    print("建立连接{}".format(url))
    yield f"链接{url}"
    print("断开连接{}".format(url))

with liftspan(url="https://www.baidu.com")as conn:
    print("基于获取连接{}".format(conn))