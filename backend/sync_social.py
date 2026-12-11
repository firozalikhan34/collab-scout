from main import Session, engine, select, SocialSnapshot, sync_social
from datetime import datetime, timezone, timedelta
def main():
    with Session(engine) as s:
        ids=list(s.scalars(select(SocialSnapshot.id)))
    for i in ids:
        with Session(engine) as s:
            x=s.scalar(select(SocialSnapshot).where(SocialSnapshot.id==i).with_for_update())
            if not x: continue
            try:
                if datetime.now(timezone.utc)-datetime.fromisoformat(x.metrics["synced_at"])<timedelta(hours=23): continue
                sync_social(s,x)
                s.commit()
            except Exception:
                s.rollback()
                x=s.get(SocialSnapshot,i)
                if x:
                    x.sync_error="Sync failed; refresh or reconnect"
                    s.commit()
if __name__=="__main__": main()
