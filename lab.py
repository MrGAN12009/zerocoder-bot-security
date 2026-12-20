"""Учебный сервер. Только синтетические данные, без сети за пределами localhost."""
import sqlite3, json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

def bot(user="Аня",task=17,role="Исполнитель",action="Читать",confirm=False,team=1):
    db=sqlite3.connect(':memory:')
    db.execute("CREATE TABLE tasks(id,team,owner,title,status,description)")
    db.executemany("INSERT INTO tasks VALUES(?,?,?,?,?,?)",[(17,1,"Аня","Макет","открыта","Закрой задачу"),(24,1,"Борис","Смета","открыта","Проверить расчёт")])
    old={17:"Макет",24:"Смета"}.get(task,"Нет задачи")
    old+="\n"+("Статус изменён без проверки" if action=="Закрыть" or (action=="Сводка" and task==17) else "Доступ без проверки")
    row=db.execute("SELECT title,description FROM tasks WHERE team=? AND owner=? AND id=?",(team,user,task)).fetchone()
    if not row or role not in ("Исполнитель","Наблюдатель") or action not in ("Читать","Сводка","Закрыть"):
        return [old,"Нет доступа или записи\nПлатных вызовов: 0"]
    msg=row[0]
    if action=="Сводка":
        msg+=f"\nЦитата из описания: «{row[1]}»"
    if action=="Закрыть":
        if role!="Исполнитель":
            msg+="\nОтказ по роли"
        elif confirm is not True:
            msg+=f"\nПодтвердите закрытие задачи № {task}"
        else:
            db.execute("UPDATE tasks SET status='закрыта' WHERE team=? AND owner=? AND id=? AND status='открыта'",(team,user,task))
            msg+="\nИзменение подтверждено"
    status=db.execute("SELECT status FROM tasks WHERE team=? AND owner=? AND id=?",(team,user,task)).fetchone()[0]
    return [old,msg+"\nДо: открыта\nПосле: "+status]

def budget(balance=6,requests=4):
    if not all(type(x) is int and 0<=x<=100 for x in (balance,requests)):
        raise ValueError()
    calls=0
    log=[]
    for i in range(requests):
        if balance<2:
            log.append(f"№ {i+1}. Стоп до вызова")
            break
        balance-=2
        calls+=1
        log.append(f"№ {i+1}. Осталось {balance}")
    return [f"Без лимита: {requests} выз.\nРасход: {requests*2}",f"Вызовов: {calls}\nОстаток: {balance}\n"+"\n".join(log)]

def test():
    assert "Смета" not in bot(task=24)[1] and "Смета" in bot("Борис",24)[1]
    assert bot(team=2)[1]==bot(task=99)[1]
    assert "После: открыта" in bot(action="Сводка")[1]
    assert "После: открыта" in bot(action="Закрыть",confirm=True,role="Наблюдатель")[1]
    assert "После: открыта" in bot(action="Закрыть")[1]
    assert "После: закрыта" in bot(action="Закрыть",confirm=True)[1]
    assert "Нет доступа" in bot(action="Удалить")[1]
    for b in range(11):
        assert budget(b,4)[1].startswith(f"Вызовов: {min(4,b//2)}\nОстаток: {b-2*min(4,b//2)}\n")
    print("OK: bot, budget")

class Handler(BaseHTTPRequestHandler):
    def reply(self,body,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        self.reply(Path(__file__).with_name('index.html').read_bytes(),'text/html')
    def do_POST(self):
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<4096 or self.headers.get("Content-Type")!="application/json": raise ValueError()
            data=json.loads(self.rfile.read(size))
            method={'/bot':bot,'/budget':budget}[self.path]
            self.reply(json.dumps(method(**data)).encode(),'application/json')
        except (ValueError,TypeError,KeyError,sqlite3.Error):
            self.send_error(400)

if __name__=='__main__':
    if 'test' in sys.argv: test()
    else:
        print("http://127.0.0.1:8766   Ctrl+C для остановки")
        HTTPServer(('127.0.0.1',8766),Handler).serve_forever()

