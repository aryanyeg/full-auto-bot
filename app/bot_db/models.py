from typing import Optional, List

from attr.validators import max_len
from sqlalchemy import String, ForeignKey, event, JSON, Integer, BOOLEAN, Text, BigInteger, Boolean
from sqlalchemy.dialects.mysql import VARCHAR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class User(Base):
    __tablename__ = "user"
    id: Mapped[int] = mapped_column(primary_key=True,autoincrement=True)
    name: Mapped[Optional[str]] = mapped_column(String(250),nullable=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger(),unique=True, index=True)
    is_admin: Mapped[bool] = mapped_column(default=False, index=True)
    is_superuser: Mapped[bool] = mapped_column(default=False)
    is_active: Mapped[bool] = mapped_column(default=True, index=True)
    is_blocked: Mapped[bool] = mapped_column(default=False, index=True)
    lord: Mapped['Lord'] = relationship("Lord", back_populates="user",lazy='selectin',viewonly=False)
    def __str__(self):
        return str(self.telegram_id)


class Realm(Base):
    __tablename__ = "realm"
    id: Mapped[int] = mapped_column(primary_key=True,autoincrement=True)
    name: Mapped[str] = mapped_column(String(250),index=True, unique=True)
    emoji: Mapped[str] = mapped_column(String(30))

    realm_media: Mapped['RealmMedia'] = relationship("RealmMedia", back_populates="realm", lazy='selectin',
                                                     cascade="all, delete-orphan",viewonly=False)
    castles: Mapped[List['Castle']] = relationship('Castle', back_populates='realm', lazy='selectin',viewonly=False)

    def __str__(self):
        return str(f'{self.name} {self.emoji}')


class RealmMedia(Base):
    __tablename__ = "realmmedia"
    realm_id: Mapped[int] = mapped_column(ForeignKey('realm.id'), primary_key=True)
    ground_campaign: Mapped[str] = mapped_column(Text,nullable=True)
    see_campaign: Mapped[str] = mapped_column(Text,nullable=True)
    air_campaign: Mapped[str] = mapped_column(Text,nullable=True)
    rocket_attack: Mapped[str] = mapped_column(Text,nullable=True)
    ground_attack: Mapped[str] = mapped_column(Text,nullable=True)
    see_attack: Mapped[str] = mapped_column(Text,nullable=True)
    air_attack: Mapped[str] = mapped_column(Text,nullable=True)
    siege: Mapped[str] = mapped_column(Text,nullable=True)
    ambush: Mapped[str] = mapped_column(Text,nullable=True)
    change_direction: Mapped[str] = mapped_column(Text,nullable=True)

    realm: Mapped[Realm] = relationship("Realm", back_populates='realm_media', lazy='selectin',viewonly=False)


@event.listens_for(Realm, "after_insert")
def create_realm_media_row(mapper, connection, target):
    connection.execute(
        RealmMedia.__table__.insert().values(realm_id=target.id)
    )


class Settings(Base):
    __tablename__ = "settings"
    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    twitter_channel_id: Mapped[str] = mapped_column(String(500),nullable=True)
    campaign_channel_id: Mapped[str] = mapped_column(String(500),nullable=True)
    start_message: Mapped[str] = mapped_column(String(500),default='به ربات خوش امدید')
    is_active: Mapped[bool] = mapped_column(BOOLEAN,default=True, index=True)
    logging_channel_id: Mapped[str] = mapped_column(String(500),nullable=True)
    is_ground_campaign_on: Mapped[bool] = mapped_column(BOOLEAN,default=True)
    is_see_campaign_on: Mapped[bool] = mapped_column(BOOLEAN,default=True)
    is_air_campaign_on: Mapped[bool] = mapped_column(BOOLEAN,default=False)
    is_rocket_attack_on: Mapped[bool] = mapped_column(BOOLEAN,default=False)
    is_ground_attack_on: Mapped[bool] = mapped_column(BOOLEAN,default=False)
    is_see_attack_on: Mapped[bool] = mapped_column(BOOLEAN,default=True)
    is_air_attack_on: Mapped[bool] = mapped_column(BOOLEAN,default=False)





class Item(Base):
    __tablename__ = "item"
    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    name: Mapped[str] = mapped_column(String(length=100), unique=True, index=True)
    verbose_name: Mapped[str] = mapped_column(String(length=150), unique=True, index=True)
    emoji: Mapped[str] = mapped_column(String(30))
    default_value: Mapped[int] = mapped_column(Integer,nullable=False)
    is_exchangable: Mapped[bool] = mapped_column(BOOLEAN,default=True)
    consumed_by_workers: Mapped[List['WorkerConsumes']] = relationship('WorkerConsumes', back_populates='item_consumed',
                                                                       lazy='selectin', cascade='all, delete-orphan',viewonly=False)

    consumed_by_soldiers: Mapped[List['SoldierConsumes']] = relationship('SoldierConsumes', back_populates='item',
                                                                         lazy='selectin', cascade='all, delete-orphan',viewonly=False)

    items_for_each_castle: Mapped[List['CastleItems']] = relationship('CastleItems', back_populates='item',lazy='select', cascade='all, delete-orphan',viewonly=False)
    update_costs: Mapped[List['BuildingUpdateCost']] = relationship('BuildingUpdateCost',back_populates='item',lazy='select', cascade='all, delete-orphan',viewonly=False)
    creation_costs: Mapped[List['BuildingCreationCost']]= relationship('BuildingCreationCost',back_populates='item',lazy='select', cascade='all, delete-orphan',viewonly=False)
    camp_creation_costs: Mapped[List['CampCreationCost']] = relationship('CampCreationCost',back_populates='item',lazy='select', cascade='all, delete-orphan',viewonly=False)
    camp_update_costs: Mapped[List['CampUpdateCost']] = relationship('CampUpdateCost', back_populates='item',lazy='select', cascade='all, delete-orphan',viewonly=False)
    buildings_efficiencies: Mapped[List['BuildingEfficiencies']] =relationship('BuildingEfficiencies',back_populates='item',lazy='select', cascade='all, delete-orphan',viewonly=False)
    def __str__(self):
        return str(self.verbose_name)


class Worker(Base):
    __tablename__ = "worker"
    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    name: Mapped[str] = mapped_column(String(length=150), index=True, unique=True)
    verbose_name: Mapped[str] = mapped_column(String(length=250), index=True, unique=True)
    emoji: Mapped[str] = mapped_column(String(30))
    default_value: Mapped[int] = mapped_column(Integer,nullable=False)
    is_exchangable: Mapped[bool] = mapped_column(BOOLEAN,default=False)
    consumed_items: Mapped[List['WorkerConsumes']] = relationship('WorkerConsumes', back_populates='consumer_worker',
                                                                  lazy='selectin',
                                                                  cascade='all, delete-orphan',viewonly=False)
    castles_with_this_workers: Mapped[List['CastleWorkers']] = relationship('CastleWorkers', back_populates='worker',lazy='select',cascade='all, delete-orphan',viewonly=False)
    creation_workers: Mapped[List['BuildingCreationWorker']] =relationship('BuildingCreationWorker',back_populates='worker',lazy='select',cascade='all, delete-orphan',viewonly=False)
    update_workers: Mapped[List['BuildingUpdateWorker']] = relationship('BuildingUpdateWorker',back_populates='worker',lazy='select',cascade='all, delete-orphan',viewonly=False)
    efficiencies_workers: Mapped[List['BuildingEfficiencyWorkers']] = relationship('BuildingEfficiencyWorkers',lazy='select',cascade='all, delete-orphan',viewonly=False,back_populates='worker')
    def __str__(self):
        return str(self.name)


class WorkerConsumes(Base):
    __tablename__ = "worker_consume"
    worker_id: Mapped[int] = mapped_column(Integer,ForeignKey("worker.id",ondelete='cascade'), primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(Integer,ForeignKey("item.id",ondelete='cascade'), primary_key=True, index=True)
    amount: Mapped[int] = mapped_column(default=1)

    consumer_worker: Mapped[Worker] = relationship("Worker", back_populates='consumed_items', lazy='selectin',viewonly=False)
    item_consumed: Mapped[Item] = relationship("Item", back_populates="consumed_by_workers", lazy='selectin',viewonly=False)

    def __str__(self):
        return str(f'{self.consumer_worker.name} {self.item_consumed.name}')


class Soldier(Base):
    __tablename__ = "soldier"
    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    name: Mapped[str] = mapped_column(String(250),index=True, unique=True)
    verbose_name: Mapped[str] = mapped_column(String(length=250), unique=True, index=True)
    emoji: Mapped[str] = mapped_column(String(30))
    default_value: Mapped[int] = mapped_column(Integer)
    is_exchangable: Mapped[bool] = mapped_column(BOOLEAN,default=False)
    coefficient: Mapped[int] = mapped_column(Integer,default=1)
    boat_space: Mapped[int] = mapped_column(Integer,default=1)

    soldier_consumes: Mapped[List['SoldierConsumes']] = relationship('SoldierConsumes', back_populates='soldier',
                                                                     cascade='all, delete-orphan', lazy='selectin',viewonly=False)
    camps: Mapped[List['Camp']] = relationship('Camp', back_populates='soldier', lazy='selectin',
                                               cascade='all, delete-orphan',viewonly=False)
    castles_with_this_soldier: Mapped[List['CastleSoldiers']] = relationship('CastleSoldiers',back_populates='soldier',lazy='select',cascade='all, delete-orphan',viewonly=False)

    def __str__(self):
        return str(self.verbose_name)


class SoldierConsumes(Base):
    __tablename__ = "soldier_consume"
    soldier_id: Mapped[int] = mapped_column(Integer,ForeignKey('soldier.id',ondelete='cascade'), primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(Integer,ForeignKey("item.id",ondelete='cascade'), primary_key=True, index=True)
    amount: Mapped[int] = mapped_column(Integer,default=1)

    soldier: Mapped[Soldier] = relationship('Soldier', back_populates='soldier_consumes', lazy='selectin',viewonly=False)
    item: Mapped[Item] = relationship('Item', back_populates='consumed_by_soldiers', lazy='selectin',viewonly=False)


class Building(Base):
    __tablename__ = "building"
    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    name: Mapped[str] = mapped_column(String(250),index=True, unique=True)
    realm: Mapped[str] = mapped_column(String(250),index=True)
    verbose_name: Mapped[str] = mapped_column(String(length=250), unique=True, index=True)
    emoji: Mapped[str] = mapped_column(String(30))
    default_level: Mapped[int] = mapped_column(Integer,default=0)

    efficiencies: Mapped[List['BuildingEfficiencies']] = relationship('BuildingEfficiencies', back_populates='building',
                                                                      cascade='all, delete-orphan', lazy='selectin',viewonly=False)
    creation_costs: Mapped[List['BuildingCreationCost']] = relationship('BuildingCreationCost',
                                                                        back_populates='building', lazy='selectin',
                                                                        cascade='all, delete-orphan',viewonly=False)
    creation_workers: Mapped[Optional[List['BuildingCreationWorker']]] = relationship('BuildingCreationWorker',
                                                                                      back_populates='building',
                                                                                      lazy='selectin',
                                                                                      cascade='all, delete-orphan',viewonly=False)
    update_costs: Mapped[List['BuildingUpdateCost']] = relationship('BuildingUpdateCost', back_populates='building',
                                                                    lazy='selectin', cascade='all, delete-orphan',viewonly=False)
    update_workers: Mapped[Optional[List['BuildingUpdateWorker']]] = relationship('BuildingUpdateWorker',
                                                                                  back_populates='building',
                                                                                  lazy='selectin',
                                                                                  cascade='all, delete-orphan',viewonly=False)
    efficiencies_workers: Mapped[Optional[List['BuildingEfficiencyWorkers']]] = relationship(
        'BuildingEfficiencyWorkers', back_populates='building', lazy='selectin', cascade='all, delete-orphan',viewonly=False)

    building_limit: Mapped['CastleLimitationBuilding'] = relationship('CastleLimitationBuilding',
                                                                      back_populates='building', lazy='selectin',
                                                                      cascade='all, delete-orphan',viewonly=False)
    castles_with_this_building : Mapped[List['CastleBuildings']] =  relationship('CastleBuildings',back_populates='building', lazy='select',cascade='all, delete-orphan',viewonly=False)

    def __str__(self):
        return str(self.verbose_name)


class BuildingEfficiencies(Base):
    __tablename__ = "building_efficiencies"
    building_id: Mapped[int] = mapped_column(Integer,ForeignKey('building.id',ondelete='cascade'), primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(Integer,ForeignKey("item.id",ondelete='cascade'), primary_key=True, index=True)
    amount: Mapped[int] = mapped_column(Integer)
    building: Mapped[Building] = relationship('Building', back_populates='efficiencies', lazy='selectin',viewonly=False)
    item: Mapped[Item] = relationship('Item',back_populates='buildings_efficiencies', lazy='noload',viewonly=False)


class BuildingEfficiencyWorkers(Base):
    __tablename__ = "building_efficiencies_workers"
    building_id: Mapped[int] = mapped_column(Integer,ForeignKey('building.id',ondelete='cascade'), primary_key=True, index=True)
    worker_id: Mapped[int] = mapped_column(Integer,ForeignKey("worker.id",ondelete='cascade'), primary_key=True, index=True)
    amount: Mapped[int] = mapped_column(Integer)
    building: Mapped[Building] = relationship('Building', back_populates='efficiencies_workers', lazy='selectin',viewonly=False)
    worker: Mapped[Worker] = relationship('Worker',back_populates='efficiencies_workers', lazy='noload',viewonly=False)


class BuildingCreationCost(Base):
    __tablename__ = "building_creation_cost"
    building_id: Mapped[int] = mapped_column(Integer,ForeignKey('building.id',ondelete='cascade'), primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(Integer,ForeignKey("item.id",ondelete='cascade'), primary_key=True, index=True)
    amount: Mapped[int] = mapped_column()

    building: Mapped[Building] = relationship('Building', back_populates='creation_costs', lazy='selectin',viewonly=False)
    item: Mapped[Item] = relationship('Item', back_populates='creation_costs', lazy='selectin',viewonly=False)


class BuildingCreationWorker(Base):
    __tablename__ = "building_creation_worker"
    building_id: Mapped[int] = mapped_column(Integer,ForeignKey('building.id',ondelete='cascade'), primary_key=True)
    worker_id: Mapped[int] = mapped_column(Integer,ForeignKey("worker.id",ondelete='cascade'), primary_key=True)
    amount: Mapped[int] = mapped_column(Integer)

    building: Mapped[Building] = relationship('Building', back_populates='creation_workers', lazy='selectin',viewonly=False)
    worker: Mapped[Worker] = relationship('Worker', back_populates='creation_workers', lazy='selectin',viewonly=False)


class BuildingUpdateCost(Base):
    __tablename__ = "building_update_cost"
    building_id: Mapped[int] = mapped_column(Integer,ForeignKey('building.id',ondelete='cascade'), primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(Integer,ForeignKey("item.id",ondelete='cascade'), primary_key=True, index=True)
    amount: Mapped[int] = mapped_column(Integer)

    building: Mapped[Building] = relationship('Building', back_populates='update_costs', lazy='selectin',viewonly=False)
    item: Mapped[Item] = relationship('Item', back_populates='update_costs', lazy='selectin',viewonly=False)


class BuildingUpdateWorker(Base):
    __tablename__ = "building_update_worker"
    building_id: Mapped[int] = mapped_column(Integer,ForeignKey('building.id',ondelete='cascade'), primary_key=True, index=True)
    worker_id: Mapped[int] = mapped_column(Integer,ForeignKey("worker.id",ondelete='cascade'), primary_key=True, index=True)
    amount: Mapped[int] = mapped_column(Integer)

    building: Mapped[Building] = relationship('Building', back_populates='update_workers', lazy='selectin',viewonly=False)
    worker: Mapped[Worker] = relationship('Worker', back_populates='update_workers', lazy='selectin',viewonly=False)


class Camp(Base):
    __tablename__ = "camp"
    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    name: Mapped[str] = mapped_column(String(250),index=True, unique=True)
    verbose_name: Mapped[str] = mapped_column(String(250),index=True, unique=True)
    emoji: Mapped[str] = mapped_column(String(30))
    realm: Mapped[str] = mapped_column(String(length=250),nullable=False,index=True)
    default_level: Mapped[int] = mapped_column(Integer,default=0)
    efficiency_soldier_id: Mapped[int] = mapped_column(Integer,ForeignKey('soldier.id',ondelete='cascade'))
    efficiency_amount: Mapped[int] = mapped_column(Integer)

    creation_costs: Mapped[List['CampCreationCost']] = relationship('CampCreationCost', back_populates='camp',
                                                                    lazy='selectin', cascade='all, delete-orphan',viewonly=False)
    update_costs: Mapped[List['CampUpdateCost']] = relationship('CampUpdateCost', back_populates='camp', lazy='selectin',
                                                                cascade='all, delete-orphan',viewonly=False)
    consumes_per_soldier_creation: Mapped[List['CampConsumes']] = relationship('CampConsumes', back_populates='camp',
                                                                               lazy='selectin',
                                                                               cascade= 'all, delete-orphan',viewonly=False)

    soldier: Mapped[Soldier] = relationship('Soldier', back_populates='camps', lazy='selectin',foreign_keys=[efficiency_soldier_id],viewonly=False)

    camp_limitation: Mapped['CastleLimitationCamp'] = relationship('CastleLimitationCamp', back_populates='camp',
                                                                   lazy='selectin', cascade='all, delete-orphan',viewonly=False)

    castles_with_this_camp: Mapped[List['CastleCamps']] = relationship('CastleCamps', back_populates='camp',lazy='select',cascade='all, delete-orphan',viewonly=False)

    def __str__(self):
        return f'{self.realm}: {self.name} {self.default_level}'


class CampCreationCost(Base):
    __tablename__ = "camp_creation_cost"
    camp_id: Mapped[int] = mapped_column(Integer,ForeignKey('camp.id',ondelete='cascade'), primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(Integer,ForeignKey("item.id",ondelete='CASCADE'), primary_key=True)
    amount: Mapped[int] = mapped_column()
    item: Mapped[Item] = relationship('Item', back_populates='camp_creation_costs', lazy='selectin',viewonly=False)
    camp: Mapped[Camp] = relationship('Camp', back_populates='creation_costs', lazy='selectin',viewonly=False)


class CampUpdateCost(Base):
    __tablename__ = "camp_update_cost"
    camp_id: Mapped[int] = mapped_column(Integer,ForeignKey('camp.id',ondelete='cascade'), primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(Integer,ForeignKey("item.id",ondelete='CASCADE'), primary_key=True)
    amount: Mapped[int] = mapped_column(Integer)
    item:Mapped[Item]= relationship('Item', back_populates='camp_update_costs', lazy='selectin',viewonly=False)
    camp: Mapped[Camp] = relationship('Camp', back_populates='update_costs', lazy='selectin',viewonly=False)


class CampConsumes(Base):
    __tablename__ = "camp_consumes"
    camp_id: Mapped[int] = mapped_column(Integer,ForeignKey('camp.id',ondelete='cascade'), primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(Integer,ForeignKey("item.id",ondelete='CASCADE'), primary_key=True)
    amount: Mapped[int] = mapped_column(Integer)

    camp: Mapped[Camp] = relationship('Camp', back_populates='consumes_per_soldier_creation', lazy='selectin',viewonly=False)


class Lord(Base):
    __tablename__ = "lord"
    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer,ForeignKey("user.id"), primary_key=True, index=True, nullable=True)
    name: Mapped[str] = mapped_column(String(250),nullable=True,index=True, unique=True)
    level: Mapped[int] = mapped_column(Integer,default=1)
    castles: Mapped[List['Castle']] = relationship('Castle', back_populates='lord', lazy='selectin',viewonly=False)
    user: Mapped[User] = relationship('User', back_populates='lord', lazy='selectin',viewonly=False)

    def __str__(self):
        return f'{self.name}'


class Castle(Base):
    __tablename__ = "castle"
    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger(),index=True, unique=True)
    castle_name: Mapped[str] = mapped_column(String(250),unique=True, index=True)
    realm_id: Mapped[int] = mapped_column(Integer,ForeignKey('realm.id'), index=True, unique=False)
    house_name: Mapped[str] = mapped_column(String(250),unique=True, index=True)
    level: Mapped[int] = mapped_column(Integer,default=1)
    lord_id: Mapped[int] = mapped_column(Integer,ForeignKey("lord.id"), index=True, nullable=True)
    popularity: Mapped[int] = mapped_column(Integer,default=20)
    spirit: Mapped[int] = mapped_column(Integer,default=20)

    realm: Mapped[Realm] = relationship('Realm', back_populates='castles', lazy='joined',viewonly=False)
    lord: Mapped[Lord] = relationship('Lord', back_populates='castles', lazy='joined',viewonly=False)
    castle_items: Mapped[List['CastleItems']] = relationship('CastleItems', back_populates='castle', lazy='joined',
                                                             cascade='all, delete-orphan',viewonly=False)
    castle_workers: Mapped[List['CastleWorkers']] = relationship('CastleWorkers', back_populates='castle',
                                                                 lazy='joined', cascade='all, delete-orphan',viewonly=False)
    castle_buildings: Mapped[List['CastleBuildings']] = relationship('CastleBuildings', back_populates='castle',lazy='joined',
                                                                     cascade='all, delete-orphan',viewonly=False)

    castle_soldiers: Mapped[List['CastleSoldiers']] = relationship('CastleSoldiers', back_populates='castle',lazy='joined',
                                                                   cascade='all, delete-orphan',viewonly=False)
    castle_camps: Mapped[List['CastleCamps']] = relationship('CastleCamps', back_populates='castle', lazy='joined',
                                                             cascade='all, delete-orphan',viewonly=False)
    castle_port: Mapped['CastlePort'] = relationship('CastlePort', lazy='noload',back_populates='castle', cascade='all, delete-orphan')
    castle_workshop: Mapped['CastleWorkShop'] = relationship('CastleWorkShop', back_populates='castle', lazy='noload',cascade='all, delete-orphan')
    castle_boats: Mapped[List['CastleBoat']] = relationship('CastleBoat',back_populates='castle', lazy='noload',cascade='all, delete-orphan')
    castle_wartools: Mapped[List['CastleWarTool']] = relationship('CastleWarTool',back_populates='castle', lazy='noload',cascade='all, delete-orphan')

    def __str__(self):
        return str(self.castle_name)


class CastleItems(Base):
    __tablename__ = "castle_items"
    castle_id: Mapped[int] = mapped_column(Integer,ForeignKey('castle.id',ondelete='cascade'), primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(Integer,ForeignKey("item.id",ondelete='cascade'), primary_key=True)
    value_amount: Mapped[int] = mapped_column(Integer)

    castle: Mapped['Castle'] = relationship('Castle', back_populates='castle_items', lazy='selectin',viewonly=False)
    item: Mapped[Item] = relationship('Item', back_populates='items_for_each_castle', lazy='selectin',viewonly=False)


class CastleWorkers(Base):
    __tablename__ = "castle_workers"
    castle_id: Mapped[int] = mapped_column(Integer,ForeignKey('castle.id'), primary_key=True, index=True)
    worker_id: Mapped[int] = mapped_column(Integer,ForeignKey("worker.id"), primary_key=True)
    value_amount: Mapped[int] = mapped_column(Integer)
    not_avaiable_worker_amount: Mapped[int] = mapped_column(Integer,default=0)
    castle: Mapped[Castle] = relationship('Castle', back_populates='castle_workers', lazy='selectin',viewonly=False)
    worker: Mapped[Worker] = relationship('Worker', back_populates='castles_with_this_workers', lazy='selectin',viewonly=False)


class CastleSoldiers(Base):
    __tablename__ = "castle_soldiers"
    castle_id: Mapped[int] = mapped_column(Integer,ForeignKey('castle.id'), primary_key=True, index=True)
    soldier_id: Mapped[int] = mapped_column(Integer,ForeignKey("soldier.id"), primary_key=True)
    value_amount: Mapped[int] = mapped_column(Integer)
    not_avaiable_soldier_amount: Mapped[int] = mapped_column(Integer,default=0)
    castle: Mapped[Castle] = relationship('Castle', back_populates='castle_soldiers', lazy='selectin',viewonly=False)
    soldier: Mapped[Soldier] = relationship('Soldier',back_populates='castles_with_this_soldier', lazy='selectin',viewonly=False)


class CastleBuildings(Base):
    __tablename__ = "castle_buildings"
    castle_id: Mapped[int] = mapped_column(Integer,ForeignKey('castle.id',ondelete='cascade'), primary_key=True, index=True)
    building_id: Mapped[int] = mapped_column(Integer,ForeignKey("building.id",ondelete='cascade'), primary_key=True)
    level_building: Mapped[int] = mapped_column(Integer)

    castle: Mapped['Castle'] = relationship('Castle', back_populates='castle_buildings', lazy='selectin',viewonly=False)
    building: Mapped[Building] = relationship('Building',back_populates='castles_with_this_building', lazy='selectin',viewonly=False)

class CastleCamps(Base):
    __tablename__ = "castle_camps"
    castle_id: Mapped[int] = mapped_column(Integer,ForeignKey('castle.id',ondelete='CASCADE'), primary_key=True, index=True)
    camp_id: Mapped[int] = mapped_column(Integer,ForeignKey("camp.id",ondelete='CASCADE'), primary_key=True)
    level_camp: Mapped[int] = mapped_column(Integer)

    castle: Mapped[Castle] = relationship('Castle', back_populates='castle_camps', lazy='selectin',viewonly=False)
    camp: Mapped[Camp] = relationship('Camp',back_populates='castles_with_this_camp', lazy='selectin',viewonly=False)


class CastleUpgradeCost(Base):
    __tablename__ = "castle_upgrade_cost"
    castle_level: Mapped[int] = mapped_column(Integer,index=True,primary_key=True)
    upgrade_cost: Mapped[dict] = mapped_column(JSON)

class CastleUpgradeWorkerCost(Base):
    __tablename__ = "castle_upgrade_worker_cost"
    castle_level: Mapped[int] = mapped_column(Integer,index=True,primary_key=True)
    upgrade_worker_cost: Mapped[dict] = mapped_column(JSON)

class CastleLimitationBuilding(Base):
    __tablename__ = "castle_limitation"
    building_id: Mapped[int] = mapped_column(Integer,ForeignKey("building.id",ondelete='CASCADE'), unique=True, index=True,primary_key=True)
    building_limitation: Mapped[dict] = mapped_column(JSON)

    building: Mapped[Building] = relationship('Building', back_populates='building_limit', lazy='selectin',viewonly=False)


class CastleLimitationCamp(Base):
    __tablename__ = "castle_limitation_camp"
    camp_id: Mapped[int] = mapped_column(Integer,ForeignKey("camp.id",ondelete='CASCADE'), unique=True, index=True,primary_key=True)
    camp_limitation: Mapped[dict] = mapped_column(JSON)
    camp: Mapped[Camp] = relationship('Camp', back_populates='camp_limitation', lazy='selectin',viewonly=False)


class CastlePort(Base):
    __tablename__ = "castle_port"
    castle_id: Mapped[int] = mapped_column(ForeignKey('castle.id'), primary_key=True)
    level: Mapped[int] = mapped_column(Integer, default=0)

    castle: Mapped[Castle] = relationship('Castle', back_populates='castle_port', lazy='selectin',viewonly=False)

class PortUpgradeCost(Base):
    __tablename__ = "portupgradecost"
    port_level: Mapped[int] = mapped_column(Integer,index=True,primary_key=True)
    port_upgrade_cost: Mapped[dict] = mapped_column(JSON)


class PortUpgradeWorkerCost(Base):
    __tablename__ = "portupgradeworkercost"
    port_level: Mapped[int] = mapped_column(Integer,index=True,primary_key=True)
    port_upgrade_worker_cost: Mapped[dict] = mapped_column(JSON)

class Boat(Base):
    __tablename__ = "boat"
    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    name: Mapped[str] = mapped_column(String(250),unique=True)
    emoji: Mapped[str] = mapped_column(String(30))
    default_amount: Mapped[int] = mapped_column(Integer,default=0)
    maximum_capacity: Mapped[int] = mapped_column(Integer,default=50)
    creatable_at_port_level: Mapped[int] = mapped_column(Integer,default=1)
    boat_creation_cost: Mapped[dict] = mapped_column(JSON)
    realm: Mapped[str] = mapped_column(String(250))
    castle_boats: Mapped[List['CastleBoat']] = relationship('CastleBoat',back_populates='boat', lazy='noload',viewonly=False)

class CastleBoat(Base):
    __tablename__ = "castle_boat"
    castle_id: Mapped[int] = mapped_column(Integer,ForeignKey('castle.id',ondelete='CASCADE'), index=True,primary_key=True)
    boat_id: Mapped[int] = mapped_column(Integer,ForeignKey('boat.id',ondelete='CASCADE'), primary_key=True)
    amount: Mapped[int] = mapped_column(Integer,default=0)

    castle : Mapped[Castle] = relationship('Castle',back_populates='castle_boats', lazy='noload',viewonly=False)
    boat: Mapped[Boat] = relationship('Boat',back_populates='castle_boats', lazy='selectin',viewonly=False)




class CastleWorkShop(Base):
    __tablename__ = "castleworkshop"
    castle_id : Mapped[int] = mapped_column(ForeignKey('castle.id',ondelete='CASCADE'),primary_key=True)
    level: Mapped[int] = mapped_column(Integer,default=0)

    castle: Mapped[Castle] = relationship('Castle',back_populates='castle_workshop', lazy='selectin',viewonly=False)




class WorkshopUpgradeCost(Base):
    __tablename__ = "workshopupgradecost"
    level: Mapped[int] = mapped_column(Integer,index=True,primary_key=True)

    workshop_creation_cost: Mapped[dict] = mapped_column(JSON)

class WorkShopWorkerUpgradeCost(Base):
    __tablename__ = "work_shop_worker_upgrade_cost"
    level: Mapped[int] = mapped_column(Integer,index=True,primary_key=True)
    workshop_creation_worker_cost: Mapped[dict] = mapped_column(JSON)

class WarTool(Base):
    __tablename__ = "wartool"
    id : Mapped[int] = mapped_column(primary_key=True,autoincrement=True,index=True)
    name: Mapped[str] = mapped_column(String(250),unique=True)
    emoji: Mapped[str] = mapped_column(String(30))
    default_amount: Mapped[int] = mapped_column(Integer,default=0)
    creatable_at_work_shop_level: Mapped[int] = mapped_column(Integer,default=1)
    boat_space : Mapped[int] = mapped_column(Integer,default=10)
    war_tool_creation_cost: Mapped[JSON] = mapped_column(JSON)
    realm: Mapped[str] = mapped_column(String(250))

    castles_wartool: Mapped[List['CastleWarTool']] = relationship('CastleWarTool',back_populates='wartool', lazy='noload',viewonly=False)


class CastleWarTool(Base):
    __tablename__ = "castle_wartool"
    castle_id:Mapped[int] = mapped_column(ForeignKey('castle.id',ondelete='CASCADE'),primary_key=True)
    wartool_id : Mapped[int] = mapped_column(ForeignKey('wartool.id',ondelete='CASCADE'),primary_key=True)
    amount: Mapped[int] = mapped_column(Integer,default=0)

    castle:Mapped[Castle] = relationship('Castle',back_populates='castle_wartools', lazy='noload',viewonly=False)
    wartool: Mapped[WarTool] = relationship('WarTool',back_populates='castles_wartool', lazy='selectin',viewonly=False)


class OtherLimitation(Base):
    __tablename__ = 'other_limitations'
    name_limitaion: Mapped[str] = mapped_column(String(250),unique=True,primary_key=True)
    limitaion: Mapped[JSON] = mapped_column(JSON)