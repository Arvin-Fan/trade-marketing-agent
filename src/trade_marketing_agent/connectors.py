"""Explicit opt-in WordPress public reads; GA4 and Meta remain disabled."""
from .models import DataGap, Source


class LiveConnectionDisabled(RuntimeError):
    pass

class ReadOnlyConnector:
    source: Source

    def status(self):
        return DataGap(self.source, "Phase 1: live connection is disabled")

    def read(self, **query):
        raise LiveConnectionDisabled(self.status().reason)

class WordPressConnector(ReadOnlyConnector):
    source = Source.WORDPRESS

    def __init__(self, *, public_read_enabled=False, client=None):
        from .wordpress import PublicWordPressClient
        self.client = client or PublicWordPressClient(enabled=public_read_enabled)
        self.public_read_enabled = public_read_enabled

    def status(self):
        if not self.public_read_enabled:
            return super().status()
        return DataGap(self.source, "Public read enabled; connection requires verified request", "unverified")

    def read(self, **query):
        if not self.public_read_enabled:
            raise LiveConnectionDisabled("WordPress requires explicit public-read opt-in")
        return self.client.get("/wp-json/wc/store/v1/products", query)

    def read_product_batch(self, snapshot_dir, *, per_page=20, resume=False):
        if not self.public_read_enabled:
            raise LiveConnectionDisabled("WordPress requires explicit public-read opt-in")
        return self.client.product_batch(snapshot_dir, per_page=per_page, resume=resume)

    @staticmethod
    def product_page_params(page=1, per_page=20):
        if type(page) is not int or page < 1:
            raise ValueError("page must be a positive integer")
        if type(per_page) is not int or not 1 <= per_page <= 20:
            raise ValueError("per_page must be between 1 and 20")
        return {"page": page, "per_page": per_page}

    def read_products(self, page=1, per_page=20):
        params = self.product_page_params(page, per_page)
        return self.read(**params)

class GA4Connector(ReadOnlyConnector):
    source = Source.GA4

    def __init__(self, *, live_enabled=False, reader=None):
        self.live_enabled, self.reader = live_enabled, reader
        self.verified = False

    def status(self):
        return DataGap(self.source, "Successful GA4 report verified" if self.verified else "No successful GA4 API read verified",
                       "connected" if self.verified else ("not_verified" if self.live_enabled else "not_connected"))

    def read(self, **query):
        if not self.live_enabled:
            raise LiveConnectionDisabled("GA4 requires explicit live opt-in and approved credentials")
        if self.reader is None:
            from .ga4_client import GA4Reader
            self.reader = GA4Reader(live_enabled=True)
        result = self.reader.read(**query)
        self.verified = True
        return result

class MetaMarketingConnector(ReadOnlyConnector):
    source = Source.META

    def __init__(self, *, live_enabled=False, reader=None):
        self.live_enabled, self.reader = live_enabled, reader

    def status(self):
        return DataGap(self.source, "Meta read-only credentials not configured" if not self.live_enabled else "Meta read-only requires verified credentials", "not_connected")

    def read(self, **query):
        if not self.live_enabled: raise LiveConnectionDisabled("Meta requires explicit read-only opt-in")
        if self.reader is None:
            from .meta_client import MetaReader
            self.reader = MetaReader()
        return self.reader.account()
