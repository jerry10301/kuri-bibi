"""Platform implementations."""

from kuri_bibi.platforms.base import BasePlatform
from kuri_bibi.platforms.buy123 import Buy123Platform
from kuri_bibi.platforms.costco import CostcoPlatform
from kuri_bibi.platforms.etmall import ETMallPlatform
from kuri_bibi.platforms.feebee import FeebeeBooksPlatform, FeebeeCoupangPlatform, FeebeePlatform, FeebeeShopeePlatform
from kuri_bibi.platforms.momo import MomoPlatform
from kuri_bibi.platforms.pchome import PChomePlatform
from kuri_bibi.platforms.pcone import PconePlatform
from kuri_bibi.platforms.pxbox import PxboxPlatform
from kuri_bibi.platforms.rakuten import RakutenPlatform
from kuri_bibi.platforms.ruten import RutenPlatform
from kuri_bibi.platforms.uniprosperity import UniProsperityPlatform
from kuri_bibi.platforms.yahoo_auction import YahooAuctionPlatform
from kuri_bibi.platforms.yahoo_shopping import YahooShoppingPlatform

__all__ = [
    "BasePlatform",
    "Buy123Platform",
    "CostcoPlatform",
    "ETMallPlatform",
    "FeebeeBooksPlatform",
    "FeebeeCoupangPlatform",
    "FeebeePlatform",
    "FeebeeShopeePlatform",
    "MomoPlatform",
    "PChomePlatform",
    "PconePlatform",
    "PxboxPlatform",
    "RakutenPlatform",
    "RutenPlatform",
    "UniProsperityPlatform",
    "YahooAuctionPlatform",
    "YahooShoppingPlatform",
]
