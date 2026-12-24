
import html
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
import json
from typing import Any
from dataclasses import dataclass
import pandas as pd

from CreateEntitlement import CreateEntitlement, UpdateEntitlement, UpdateEntitlementState
from CreatePartNumber import CreatePartNumber
from CreateProduct import CreateProduct
from CreateSuite import CreateSuite
from GetEntitlementDetails import GetEntitlementCount
from UpdateAccount import CreateAccount, UpdateAccount
from UpdateSuite import UpdateSuite
from DeleteFeature import DeleteFeature
from DeploySuite import DeploySuite
from GetFeatures import GetFeatures

ROOT = Path(r"C:\Users\juliansmith\OneDrive - Flexera, Inc\Assignments\Velotic\thingworx")
ROOT_P = Path(r"a:\Velotic\proficy")
PRODUCER="flex1879-uat.flexnetoperations.com"
# SOAP_URL = "https://flex1879-uat.flexnetoperations.com/flexnet/services/v3/ProductPackagingService"
BEARER_TOKEN = "rna_1d532555e9e08188072902dcbe3c860e5f4f67337158"


@dataclass
class Feature:
    name: str
    version: str
    description: str
    vendorString: str
    quantity: str

@dataclass
class Product:
    name: str
    version: str
    description: str
    productName: str
    isForced: str
    isForcedException: str
    delayedEnforcement: str
    licenseModel: str
    quantity: str
    features: list[Feature] = field(default_factory=list)

@dataclass
class Suite:
    name: str
    version: str
    description: str
    productName: str
    isForced: str
    isForcedException: str
    delayedEnforcement: str
    licenseModel: str
    products: list[Product] = field(default_factory=list)

@dataclass
class Orderables:
    accepted: list[Suite] = field(default_factory=list)
    accepted_products:list[Product] = field(default_factory=list)
    accepted_featureless_products:list[Product] = field(default_factory=list)
    accepted_features: list[Feature] = field(default_factory=list)
    rejected: list[Suite] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)

@dataclass
class ThingWorxData:
    orderables:Orderables
    unnamed_servicables_with_no_features: list[Product] = field(default_factory=list)
    named_servicables_with_no_features: list[Product] = field(default_factory=list)
    accepted_orderables_with_no_product_name: list[Suite] = field(default_factory=list)

def delete_all_features():
    service = GetFeatures(PRODUCER)
    response = service.execute(page_number=1, batch_size=512)
    print(response.content)

    if response.status_code == 200:
        doc = ET.fromstring(html.unescape(response.content.decode("utf-8")))

        ns = {
            "fs": "urn:v3.webservices.operations.flexnet.com"
        }

        unique_ids = [
            item.findtext("fs:uniqueId", namespaces=ns)
            for item in doc.findall(".//fs:feature", ns)
        ]

        print("\n".join(unique_ids))

        service = DeleteFeature(PRODUCER)

        for i in range(0, len(unique_ids), 25):

            values = unique_ids[i:i + 25]

            response = service.execute_many(values=values)

            print(i, values, response.status_code)

            if response.status_code != 200:
                print(i, response.status_code, response.content)



class Constants:
    LICENSE_TECHNOLOGY = 'FlexNet Licensing'
    LICENSE_GENERATOR = 'demo'
    LICENSE_MODEL = 'THINGWORX'
    FEATURE_VERSION = '8.0'
    SUITE_VERSION = 'Orderable'
    PRODUCT_VERSION = 'Serviceable'
    ATT_PRODUCT_NAME = "ProductName"
    ATT_DELAYED_ENFORCEMENT = "DelayedEnforcement"
    ATT_LICENSE_MODEL = "LicenseModel"
    ATT_IS_ENFORCED = "IsEnforced"
    ATT_IS_ENFORCED_EXCEPTION = "IsEnforcedException"

    @staticmethod
    def integer_string(value: str) -> str:
        # print("VERSION", value)
        whole, dot, fraction = value.partition(".")

        if dot and int(fraction) != 0:
            raise ValueError(f"Not an integer: {value}")

        return str(int(whole))


def create_features(features, feature_version):
    service = CreateFeature(PRODUCER, BEARER_TOKEN)

    for feature in features:

        payload = (service.make_feature(
            name=feature["name"],
            version=feature_version,
            version_format="FIXED",
            description=feature["description"],
            vendor_string=feature["vendorString"])
        )

        response = service.execute(payload)

        print(response)

def create_products(products, license_technology, license_generator, license_model, product_version, feature_version):
    service = CreateProduct(PRODUCER, BEARER_TOKEN)

    index = 0

    ## products may be duplicated because of suite counts

    unique_products = {obj["name"]: obj for obj in products}

    for product in unique_products.values():
        # print(feature)
        index += 1
        print(f"{index} of {len(unique_products)} {product["name"]}")
        if index > 10:
            exit(0)

        features = [ service.make_feature(
            name=feature["name"],
            version=feature_version,
            count=Constants.integer_string(feature["quantity"]))
            for feature in product["features"]
        ]

        attributes = [
            service.make_boolean_attribute(
                name=name,
                value=value
            ) if is_bool else
            service.make_string_attribute(
                name=name,
                value=value
            )
            for name, value, is_bool in [
                (Constants.ATT_LICENSE_MODEL, product["licenseModel"], False),
                (Constants.ATT_DELAYED_ENFORCEMENT, product["delayedEnforcement"], False),
                (Constants.ATT_PRODUCT_NAME, product["productName"], False),
                (Constants.ATT_IS_ENFORCED, product["isForced"], True),
                (Constants.ATT_IS_ENFORCED_EXCEPTION, product["isForcedException"], True),
            ]
        ]

        response = service.execute(
            name=product["name"],
            version=product_version,
            description=product["description"],
            technology=license_technology,
            generator=license_generator,
            models=license_model,
            features=features,
            attributes=attributes
        )

        reason = service.get_failed_reason(response.content)
        if response.status_code == 200:
            if reason:
                if not reason.__contains__("Serviceable is a duplicate"):
                    print(product["name"], response.status_code, reason)
            else:
                print(product["name"], response.status_code)
        else:
            print(service.request_body)
            print(response.content)
            exit(0)

def boolean_string(value: str) -> str:
    return "true" if value.strip().lower() == "true" else "false"

def create_suites(suites, license_technology, license_generator, license_model, product_version, suite_version):
    service = CreateSuite(PRODUCER, BEARER_TOKEN)

    index = 0

    for suite in suites:
        # print(feature)
        index += 1
        print(f"{index} of {len(suites)} {suite["name"]}")

        # pprint(product["features"])
        products = [service.make_product(
            name=product["name"],
            version=product_version,
            count=Constants.integer_string(product["quantity"]))

            for product in suite["products"]
        ]

        attributes = [
            service.make_boolean_attribute(
                name=name,
                value=boolean_string(value)
            ) if is_bool else
            service.make_string_attribute(
                name=name,
                value=value
            )
            for name, value, is_bool in [
                (Constants.ATT_LICENSE_MODEL, suite["licenseModel"], False),
                (Constants.ATT_DELAYED_ENFORCEMENT, suite["delayedEnforcement"], False),
                (Constants.ATT_PRODUCT_NAME, suite["productName"], False),
                (Constants.ATT_IS_ENFORCED, suite["isForced"], True),
                (Constants.ATT_IS_ENFORCED_EXCEPTION, suite["isForcedException"], True),
            ]
        ]

        response = service.execute(
            name=suite["name"],
            version=suite_version,
            description=suite["description"],
            technology=license_technology,
            generator=license_generator,
            models=license_model,
            products=products,
            attributes=attributes
        )

        reason = service.get_failed_reason(response.content)
        if response.status_code == 200:
            if reason:
                if not reason.__contains__("is a duplicate"):
                    print(suite["name"], response.status_code, reason)
            else:
                print(suite["name"], response.status_code)
        else:
            print(service.request_body)
            print(response.content)
            exit(0)

def deploy_suites(suites, license_technology, license_generator, license_model, product_version, suite_version):
    service = DeploySuite(PRODUCER, BEARER_TOKEN)

    index = 0

    for suite in suites:
        # print(feature)
        index += 1
        print(f"{index} of {len(suites)} {suite["name"]}")

        # pprint(product["features"])
        suites = [ service.make_suite_body(suite["name"], "Orderable") ]

        response = service.execute(
            suites=suites
        )

        reason = service.get_failed_reason(response.content)
        if response.status_code == 200:
            if reason:
                if not reason.__contains__("is a duplicate"):
                    print(suite["name"], response.status_code, reason)
            else:
                print(suite["name"], response.status_code)
        else:
            print(service.request_body)
            print(response.status_code)
            print(response.content)
            exit(0)

def update_suites(suites, model_name):
    service = UpdateSuite(PRODUCER, BEARER_TOKEN)

    index = 0

    for suite in suites:
        # print(feature)
        index += 1
        print(f"{index} of {len(suites)} {suite["name"]}")

        response = service.execute(
            name=suite["name"],
            version="Orderable",
            model_name=model_name
        )

        reason = service.get_failed_reason(response.content)
        if response.status_code == 200:
            if reason:
                if not reason.__contains__("is a duplicate"):
                    print(suite["name"], response.status_code, reason)
            else:
                print(suite["name"], response.status_code)
        else:
            print(service.request_body)
            print(response.status_code)
            print(response.content)
            exit(0)

@dataclass
class Entitlement:
    customerId: str
    orderableId: str
    orderableDescription: str
    orderId: str
    licenseType: str
    svcStartDate: str
    calcEndDate: str
    svcTermDate: str
    subEndDate: str
    quantity: str

def deploy_entitlements(entitlements: dict[str, Entitlement]):
    service = CreateEntitlement(PRODUCER, BEARER_TOKEN)

    print("entitlements", type(entitlements))

    total = len(entitlements)

    for index, (key, ent) in enumerate(entitlements.items(), start=1):
        print(index, total)

        acts = [
            service.get_line_item(
                product_name=line['part_number'],
                product_version='Orderable',
                description=line['description'],
                license_model='THINGWORX AP OD',
                quantity=line['quantity'],
                order_id=line['subscription_number'],
                start_date=line['start_date'],
                end_date=line['end_date']
            )
            for line in ent["lines"]
        ]

        request, response = service.execute(
            ent_id=ent["id"].split('.')[0],
            description="",
            sold_to=ent["sold_to"],
            lines=acts
        )

        reason = service.get_failed_reason(response.content)

        if response.status_code == 200:
            if reason:
                print(response.status_code, reason)
            # else:
            #     print(response.status_code)
        else:
            # print(request.soap_request_payload)
            print(response.status_code, reason)
            return

def deploy_thingworx_additional_accounts(entitlements: dict[str, Entitlement]):
    service = CreateAccount(PRODUCER, BEARER_TOKEN)

    print("entitlements", type(entitlements))

    account_ids = set([ ent["sold_to"] for ent in entitlements.values() ])

    for sold_to in account_ids:
        print(sold_to)

        response, request = service.execute(
            account_id=sold_to,
            account_name="THINGWORX " + str(sold_to)
        )

        reason = service.get_failed_reason(response.content)

        if response.status_code == 200:
            if reason:
                print(response.status_code, reason)
            else:
                print(response.status_code)
        else:
            print(request.soap_request_payload)
            print(response.status_code)
            print(response.content)
            print(response.status_code, reason)
            return

def update_thingworx_accounts():
    service = CreateAccount(PRODUCER, BEARER_TOKEN)

    df = pd.read_excel(
        ROOT / "ThingWorx_LM_Extracts_20261030.xlsx",
        sheet_name="Hosts with LP requests",
        engine="openpyxl"
    )

    accounts = {
        (row["CUSTOMER_NUMBER"], row["CUST_NAME"])
        for _, row in df.iterrows()
    }

    for index, (customer_number, customer_name) in enumerate(accounts, start=1):
        print(f'{index} of {len(accounts)}', customer_number, customer_name)

        response, request = service.execute(
            account_id=customer_number,
            account_name=customer_name
        )

        reason = service.get_failed_reason(response.content)

        if response.status_code == 200:
            if reason:
                print(response.status_code, reason)
            else:
                print(response.status_code)
        else:
            print(request.soap_request_payload)
            print(response.status_code)
            print(response.content)
            print(response.status_code, reason)
            return


def load_thingworx_data():
    print("Loading ThingWorx data...")

    orderables = None

    with open(ROOT / "ptc-revenera-orderables.json", "r", encoding="utf-8") as f:
        orderables = json.load(f)

    update_suites(
        suites=orderables["orderables"]["accepted"],
        ### constant values
        model_name="THINGWORX AP OD"
    )

def load_thingworx_entitlements():
    print("Loading ThingWorx entitlements...")

    entitlements = None

    with open(ROOT / "thingworx-historical-entitlements.json", "r", encoding="utf-8") as f:
        entitlements = json.load(f)

    # deploy_thingworx_additional_accounts(entitlements)
    deploy_entitlements(entitlements)

@dataclass(frozen=True)
class ProductData:
    name: str
    productCode: str
    description: str
    businessType: str
    licenseType: str
    family: str
    subFamily: str

def load_thingworx_part_numbers():
    print("Loading ThingWorx products...")

    df = pd.read_excel(
        ROOT / "Velotic Product Master 10-20-2026.xlsx",
        sheet_name="Velotic Product Master 10-20-20",
        engine="openpyxl"
    )

    selected = [
        ProductData(*row)
        for row in df.loc[
            df["Family"].isin([
                "ThingWorx SCO",
                "Thingworx SCP",
                "ThingWorx DPM"
            ]),
            [
                "Name",
                "ProductCode",
                "Description",
                "Legacy_Business__c",
                "License_Type__c",
                "Family",
                "Product_Sub_Family__c"
            ]
        ].fillna("").itertuples(index=False, name=None)
    ]

    service = CreatePartNumber(PRODUCER, BEARER_TOKEN)
    print(selected)

from dataclasses import dataclass, field

from dataclasses import dataclass

@dataclass(frozen=True)
class LineItem:
    part_number: str
    description: str
    quantity: str
    start_date: str
    end_date: str
    subscription_number: str
    asset_id:str

    def validate(self, item: LineItem) -> None:
        assert self.asset_id == item.asset_id, "Asset ID mismatch"
        assert self.part_number == item.part_number, "Part number mismatch"
        assert self.description == item.description, "Description mismatch"
        assert self.quantity == item.quantity, "Quantity mismatch"
        assert self.start_date == item.start_date, "Start date mismatch"
        assert self.end_date == item.end_date, "End date mismatch"
        assert self.subscription_number == item.subscription_number, "Subscription number mismatch"


@dataclass(frozen=True)
class Entitlement:
    id: str
    sold_to: str
    lines: list[LineItem] = field(default_factory=list)

def to_date(text:str) -> date:
    return pd.to_datetime(text, format="%m/%d/%Y %I:%M:%S.%f %p").date()







@dataclass(frozen=True)
class Account:
    sfdc_account_id: str
    account_name: str
    legacy_gev_csn: str
    legacy_ptc_csn: str
    csn: str

def nodp(value:Any) -> str:
    return str(value).split('.')[0]

def update_thingworx_entitlements():
    print("Loading ThingWorx entitlements...")

    df = pd.read_excel(
        ROOT / "Velotic Merged Accounts Legacy and Go-Forward CSNs.xlsx",
        sheet_name="Extracts File_2026-11-30-1432",
        engine="openpyxl"
    )

    accounts: dict[str, Account] = {
        row["Account Id"]: Account(
            sfdc_account_id=row["Account Id"],
            account_name=row["Account Name"],
            legacy_gev_csn=str(row["Legacy GEV CSN"]).split('.')[0],
            legacy_ptc_csn=str(row["Legacy PTC Customer Number"]).split('.')[0],
            csn=str(row["Go-Forward CSN"]).split('.')[0]
        )
        for _, row in df.iterrows()
    }

    entitlements = None

    with open(ROOT / "thingworx-historical-entitlements.json", "r", encoding="utf-8") as f:
        entitlements = json.load(f)

    data: dict[str, list[dict]] = {}

    for ent in entitlements.values():
        acc = next(
            (acc for acc in accounts.values()
                if acc.legacy_ptc_csn == str(ent["sold_to"]).split('.')[0]),
            None
        )

        if acc and acc.legacy_ptc_csn != acc.csn:
            data.setdefault(acc.sfdc_account_id, []).append(ent)

    service = UpdateEntitlement(PRODUCER, BEARER_TOKEN)

    csns: list[str] = [
        "1000003406",
        "1000004291",
        "1000003842",
        "1000005385",
        "1000003566",
        "1000004712",
        "1000004366",
        "1000004005",
        "1000003892",
        "1000004536",
        "1000005186",
        "1000004096",
        "1000005199",
        "1000003668",
        "1000003117",
        "1000003320",
        "1000002612",
        "1000004739",
        "1000004597",
        "1000004500",
        "1000003812",
        "1000002467",
        "1000005307",
        "1000002418",
        "1000002558",
        "1000004240",
        "1000004189",
        "1000002653",
        "1000004799",
        "1000004215",
    ]

    for csn in csns:
        accs = next(
            (acc for acc in accounts.values() if acc.csn == csn),
            None
        )

        ents = [
            ent for ent in entitlements.values()
            if nodp(ent["sold_to"]) == accs.legacy_ptc_csn
        ]

        for ent in ents:
            print(ent["id"], ent["sold_to"], accs)
            request, response = service.execute(
                ent_id=nodp(ent["id"]),
                sold_to=accs.csn
            )

            reason = service.get_failed_reason(response.content)

            if response.status_code == 200:
                if reason:
                    print(response.status_code, reason)
                else:
                    print(response.status_code)
            else:
                print(request.soap_request_payload)
                print(response.status_code)
                print(response.content)
                print(response.status_code, reason)
                return


##############################################

THINGWORX_ENTITLEMENTS_JSON = "latest-thingworx-historical_entitlements.json"
THINGWORX_ACCOUNT_MAPPINGS_JSON = "latest-thingworx-account-mappings.json"

def format_as_integer_string(value) -> str:
    """Convert a value an itegral string, handling NaN."""
    return str(int(value)) if pd.notna(value) else ""

def trim(value) -> str:
    return str(value).strip()

def format_as_yyyy_mm_dd(value) -> str:
    return to_date(value).strftime("%Y-%m-%d")

def parse_and_create_thingworx_entitlements_json():
    print("Loading ThingWorx entitlements...")

    df = pd.read_excel(
        ROOT / "ThingWorx_LM_Extracts_20261030.xlsx",
        sheet_name="EAM Entitlements",
        engine="openpyxl"
    )

    entitlements: dict[str, Entitlement] = {}

    for index, row in df.iterrows():
        if str(row["Velotic Orderable"]).strip().lower() == "yes":

            order_id = format_as_integer_string(row["ORIG_ORDER"])
            subscription_number = trim(row["SUBSCRIPTION_NUMBER"])
            asset_id = trim(row["ORD_ASSETID"])

            if not order_id:
                order_id = subscription_number

            line = LineItem(
                part_number=trim(row["ORD_PARTNO"]),
                description=trim(row["ORD_PARTDESC"]),
                quantity=format_as_integer_string(row["ORD_QTY"]),
                start_date=format_as_yyyy_mm_dd(row["SVC_STARTDATE"]),
                end_date=format_as_yyyy_mm_dd(row["CALCULATEDENDDATE"]),
                subscription_number=subscription_number,
                asset_id=asset_id,
            )

            if order_id not in entitlements:
                entitlements[order_id] = Entitlement(
                    id=order_id,
                    sold_to=format_as_integer_string(row["ORD_CUSTNO"]),
            )

            ent = entitlements[order_id]

            actual_line = next(
                (l for l in ent.lines if l.asset_id == line.asset_id),
                None
            )

            if actual_line:
                try:
                    actual_line.validate(line)
                except AssertionError as e:
                    print(index, actual_line, line, e)
            else:
                ent.lines.append(line)

    print(f"Total orderable records: {len(entitlements)}")

    with open(ROOT / THINGWORX_ENTITLEMENTS_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {str(k): asdict(v) for k, v in entitlements.items()},
            f,
            indent=4,
            default=str
        )

def parse_account_mappings_json():
    print("Loading Accopunt mappings...")

    df = pd.read_excel(
        ROOT / "Velotic Merged Accounts Legacy and Go-Forward CSNs.xlsx",
        sheet_name="Extracts File_2026-11-30-1432",
        engine="openpyxl"
    )

    accounts: dict[str, Account] = {
        row["Account Id"]: Account(
            sfdc_account_id=trim(row["Account Id"]),
            account_name=trim(row["Account Name"]),
            legacy_gev_csn=format_as_integer_string(row["Legacy GEV CSN"]),
            legacy_ptc_csn=format_as_integer_string(row["Legacy PTC Customer Number"]),
            csn=format_as_integer_string(row["Go-Forward CSN"])
        )
        for _, row in df.iterrows()
    }

    print(f"Total accpint records: {len(accounts)}")

    with open(ROOT / THINGWORX_ACCOUNT_MAPPINGS_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {str(k): asdict(v) for k, v in accounts.items()},
            f,
            indent=4,
            default=str
        )

def create_thingworx_entitlements(entitlements: dict[str, Entitlement], accounts: list[Account], missing_ids :list[str]):
    service = CreateEntitlement(PRODUCER, BEARER_TOKEN)

    total = len(entitlements)

    errors: list[tuple[str, Entitlement, str, str]] = []
    for index, (key, ent) in enumerate(entitlements.items(), start=1):

        if str(ent["id"]) not in missing_ids:
            continue

        original_sold_to = str(ent["sold_to"])

        mod_sold_to: str = next(
            (
                str(acc["csn"])
                for acc in accounts
                if acc["legacy_ptc_csn"] == original_sold_to
            ),
            ""
        )

        if not mod_sold_to:
            print(index, total, f"Sold-to {original_sold_to} not mapped")
            mod_sold_to = original_sold_to
        else:
            print(index, total, f"Sold-to {original_sold_to} mapped to {mod_sold_to}")

        acts = []

        for line in ent["lines"]:
            params = {
                "product_name": line["part_number"],
                "product_version": "Orderable",
                "description": line["description"],
                "license_model": "THINGWORX AP OD",
                "quantity": line["quantity"],
                "order_id": line["subscription_number"],
                "start_date": line["start_date"],
            }

            if line["end_date"]:
                params["end_date"] = line["end_date"]
                act = service.get_line_item(**params)
            else:
                act = service.get_perpetual_line_item(**params)

            acts.append(act)

        request, response = service.execute(
            ent_id=ent["id"],
            description="",
            sold_to=mod_sold_to,
            lines=acts,
            auto_deploy=True,
            operation="CREATE_OR_IGNORE"
        )

        reason = request.get_failed_reasons()

        print(response.status_code, reason)

        if response.status_code != 200:
            print(request.soap_request_payload)
    #
    # with open(ROOT / "thingworx-errors.json", "w", encoding="utf-8") as f:
    #     json.dump(
    #         [
    #             {
    #                 "reason": reason,
    #                 "entitlement": ent,
    #                 "original_sold_to": original_sold_to,
    #                 "mod_sold_to": mod_sold_to
    #             }
    #             for reason, ent, original_sold_to, mod_sold_to in errors
    #         ],
    #         f,
    #         indent=4,
    #         default=str
    #     )

def update_thingworx_entitlement_states(entitlements):
    print("Loading ThingWorx entitlements and setting state=DEPLOYED...")

    service = UpdateEntitlementState(PRODUCER, BEARER_TOKEN)

    for index, ent in enumerate(entitlements.values()):

        id = ent["id"]
        sold_to = ent["sold_to"]

        print(index, len(entitlements), id, sold_to)

        request, response = service.execute(
            entitlement_id=id,
            state="DEPLOYED"
        )

        reason = request.get_failed_reasons()

        if response.status_code == 200:
            if reason:
                print(response.status_code, reason)
            # else:
            #     print(response.status_code)
        else:
            # print(request.soap_request_payload)
            print(response.status_code, reason)
            return

############ THIS IS THE BEST MODEL ############

@dataclass(frozen=True)
class GetEntitlementCountData:
    service: GetEntitlementCount
    index: int
    total: int
    ent : Entitlement

    def run(self):
        id = self.ent["id"]

        request, response = self.service.execute(
            entitlement_id=id,
            search_type="EQUALS"
        )

        return {
            "id": id,
            "index": self.index,
            "status":request.get_tag("status"),
            "count":request.get_tag("count")
        }

def get_thingworx_entitlement_states(entitlements, missing_ids:list[str]):

    service = GetEntitlementCount(PRODUCER, BEARER_TOKEN)

    with ThreadPoolExecutor(max_workers=4) as executor:

        futures = []

        for index, ent in enumerate(
            ent for ent in entitlements.values()
                if str(ent["id"]) in missing_ids):

            data = GetEntitlementCountData(
                service=service,
                index=index,
                total=len(entitlements),
                ent=ent,
            )
            futures.append(executor.submit(data.run))

     # Wait for completion and propagate exceptions
        for future in as_completed(futures):
            result = future.result()
            print(json.dumps(result, separators=(",", ":")), flush=True)

if __name__ == "__main__":
    print("Here we go...")
    # parse_and_create_thingworx_entitlements_json()
    # parse_account_mappings_json()

    with open(ROOT / THINGWORX_ENTITLEMENTS_JSON, "r", encoding="utf-8") as f:
        local_entitlements = json.load(f)

    with open(ROOT / THINGWORX_ACCOUNT_MAPPINGS_JSON, "r", encoding="utf-8") as f:
        local_accounts = list(json.load(f).values())

    missing_ids = [
        "3456880",
        "3468847",
        "3573003"
    ]
    create_thingworx_entitlements(local_entitlements, local_accounts, missing_ids)

    # update_thingworx_entitlement_states(local_entitlements)
    # get_thingworx_entitlement_states(local_entitlements, missing_ids)