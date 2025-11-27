import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd

class Databases():
    def __init__(self):
        self.db = psycopg2.connect(
            host='192.168.0.39', 
            dbname='ais_fap',
            user='postgres',
            password='Magpie12#$',
            port=5435)
        self.cursor = self.db.cursor(cursor_factory=RealDictCursor)
    
    def connAnotherDB(self, host, db, user, passwd, port):
        self.db = psycopg2.connect(
            host=host, 
            dbname=db,
            user=user,
            password=passwd,
            port=port)
        self.cursor = self.db.cursor(cursor_factory=RealDictCursor)
        
    def __del__(self):
        self.cursor.close()
        self.db.close()

    def execute(self,query,args=()):
        # self.cursor.execute(query)
        # row = self.cursor.fetchall()
        try:
            self.cursor.execute(query)
            result = self.cursor.fetchall()
        except psycopg2.Error as e :
            result = ("read DB err", e)
        
        return result
    
    def executeSingleRow(self,query,args=()):
        # self.cursor.execute(query)
        # row = self.cursor.fetchall()
        try:
            self.cursor.execute(query)
            result = self.cursor.fetchone()
        except psycopg2.Error as e :
            result = ("read DB err", e)
        
        return result
    
    def searchToDF(self,query,args=()):        
        try:
            self.cursor.execute(query)
            data = self.cursor.fetchall()
            cols = []
            for elt in self.cursor.description :
                cols.append(elt[0])
            result = pd.DataFrame(data=data, columns=cols)
        except Exception as e :
            result = ("read DB err", e)
        
        return result


    def execDMLQuery(self,query,args=()): # insert / update / delete
        self.cursor.execute(query, args)
        self.db.commit()                

    def commit(self):
        self.cursor.commit()


