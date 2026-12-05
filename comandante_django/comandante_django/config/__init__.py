# Si mysqlclient no se pudo instalar, usa PyMySQL como reemplazo
try:
    import MySQLdb  # noqa: F401
except ImportError:
    try:
        import pymysql
        pymysql.install_as_MySQLdb()
    except ImportError:
        pass
