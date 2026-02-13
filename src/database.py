from sqlalchemy import Column, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

Base = declarative_base()

class TicketModel(Base):
    __tablename__ = 'tickets'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    chat_id = Column(Integer, nullable=False)
    merchant = Column(String)
    date = Column(String)
    total = Column(String)
    currency = Column(String, default='EUR')
    image_path = Column(String, nullable=False)
    raw_text = Column(Text)
    created_at = Column(String, nullable=False)

# Configuración del motor y la sesión
engine = create_engine('sqlite:///scanshop.db')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

def save_ticket(user_id, chat_id, merchant, date, total, image_path, raw_text):
    """Guarda un registro de ticket en la base de datos."""
    session = Session()
    try:
        new_ticket = TicketModel(
            user_id=user_id,
            chat_id=chat_id,
            merchant=merchant,
            date=date,
            total=total,
            image_path=image_path,
            raw_text=raw_text,
            created_at=datetime.now().isoformat()
        )
        session.add(new_ticket)
        session.commit()
    finally:
        session.close()
