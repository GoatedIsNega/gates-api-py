import datetime


class Entry:
    __slots__ = ("name", "label", "category", "price", "adapter", "timeout", "mass")

    def __init__(self, name, label, adapter, category="charge", price=None, timeout=120.0, mass=True):
        self.name = name
        self.label = label
        self.adapter = adapter
        self.category = category
        self.price = price
        self.timeout = timeout
        self.mass = mass

    def now_year(self):
        return datetime.datetime.now().year

    def now_month(self):
        return datetime.datetime.now().month


class Registry:
    __slots__ = ("_by_name", "_order")

    def __init__(self):
        self._by_name = {}
        self._order = []

    def add(self, name, label, adapter, category="charge", price=None, timeout=120.0, mass=True):
        key = name.lower()
        if key in self._by_name:
            entry = self._by_name[key]
            entry.label = label
            entry.adapter = adapter
            entry.category = category
            entry.price = price
            entry.timeout = timeout
            entry.mass = mass
            return entry
        entry = Entry(key, label, adapter, category, price, timeout, mass)
        self._by_name[key] = entry
        self._order.append(entry)
        return entry

    def remove(self, name):
        key = name.lower()
        entry = self._by_name.pop(key, None)
        if entry is not None:
            self._order.remove(entry)
        return entry

    def get(self, name):
        return self._by_name.get(name.lower())

    def all(self):
        return list(self._order)

    def mass(self):
        return [e for e in self._order if e.mass and e.adapter is not None]

    def names(self):
        return [e.name for e in self._order]

    def __len__(self):
        return len(self._order)


REGISTRY = Registry()