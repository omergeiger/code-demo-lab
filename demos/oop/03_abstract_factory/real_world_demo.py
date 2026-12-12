#!/usr/bin/env python3
"""
Abstract Factory — families of related objects without specifying concrete classes.

Real-world scenario: a cloud provisioning tool needs to create compute instances,
object-storage buckets, and managed databases. The same provisioning logic works
for AWS and GCP — swap the factory and every resource type changes together,
preventing an EC2 paired with Cloud SQL by accident.
"""

from abc import ABC, abstractmethod


# ── Abstract products ─────────────────────────────────────────────────────────

class ComputeInstance(ABC):
    @abstractmethod
    def launch(self) -> str: ...

    @abstractmethod
    def instance_type(self) -> str: ...


class ObjectStore(ABC):
    @abstractmethod
    def create_bucket(self, name: str) -> str: ...

    @abstractmethod
    def service_name(self) -> str: ...


class ManagedDatabase(ABC):
    @abstractmethod
    def provision(self, db_name: str) -> str: ...

    @abstractmethod
    def engine(self) -> str: ...


# ── AWS products ──────────────────────────────────────────────────────────────

class EC2Instance(ComputeInstance):
    def instance_type(self) -> str: return "t3.medium"
    def launch(self) -> str:
        return f"Launched EC2 {self.instance_type()} in us-east-1"

class S3Bucket(ObjectStore):
    def service_name(self) -> str: return "Amazon S3"
    def create_bucket(self, name: str) -> str:
        return f"Created s3://{name} on {self.service_name()}"

class RDSDatabase(ManagedDatabase):
    def engine(self) -> str: return "PostgreSQL 15 on RDS"
    def provision(self, db_name: str) -> str:
        return f"Provisioned '{db_name}' with {self.engine()}"


# ── GCP products ──────────────────────────────────────────────────────────────

class ComputeEngineInstance(ComputeInstance):
    def instance_type(self) -> str: return "n2-standard-2"
    def launch(self) -> str:
        return f"Launched GCE {self.instance_type()} in us-central1"

class GCSBucket(ObjectStore):
    def service_name(self) -> str: return "Google Cloud Storage"
    def create_bucket(self, name: str) -> str:
        return f"Created gs://{name} on {self.service_name()}"

class CloudSQLDatabase(ManagedDatabase):
    def engine(self) -> str: return "PostgreSQL 15 on Cloud SQL"
    def provision(self, db_name: str) -> str:
        return f"Provisioned '{db_name}' with {self.engine()}"


# ── Abstract factory ──────────────────────────────────────────────────────────

class CloudFactory(ABC):
    @abstractmethod
    def create_compute(self) -> ComputeInstance: ...

    @abstractmethod
    def create_storage(self) -> ObjectStore: ...

    @abstractmethod
    def create_database(self) -> ManagedDatabase: ...

    def provider(self) -> str:
        return self.__class__.__name__.replace("Factory", "")


class AWSFactory(CloudFactory):
    def create_compute(self)  -> ComputeInstance: return EC2Instance()
    def create_storage(self)  -> ObjectStore:     return S3Bucket()
    def create_database(self) -> ManagedDatabase: return RDSDatabase()


class GCPFactory(CloudFactory):
    def create_compute(self)  -> ComputeInstance: return ComputeEngineInstance()
    def create_storage(self)  -> ObjectStore:     return GCSBucket()
    def create_database(self) -> ManagedDatabase: return CloudSQLDatabase()


# ── Provisioner — knows only CloudFactory ─────────────────────────────────────

def provision_stack(factory: CloudFactory, app_name: str) -> None:
    print(f"\n  ── {factory.provider()} stack for '{app_name}' ──")
    vm    = factory.create_compute()
    store = factory.create_storage()
    db    = factory.create_database()
    print(f"  {vm.launch()}")
    print(f"  {store.create_bucket(f'{app_name}-assets')}")
    print(f"  {db.provision(f'{app_name}_db')}")


# ── Demo ──────────────────────────────────────────────────────────────────────

print("=== Abstract Factory: Cloud Infrastructure Provisioner ===\n")

for factory in [AWSFactory(), GCPFactory()]:
    provision_stack(factory, "payments-service")

print("\nSwapping AWSFactory → GCPFactory changes every resource consistently.")
print("No risk of provisioning an EC2 instance alongside a Cloud SQL database.")
