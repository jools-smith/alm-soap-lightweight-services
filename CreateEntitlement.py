from dataclasses import dataclass
from string import Template
from xml.etree import ElementTree as ET

from requests import Response

from SoapRequest import SoapRequest


@dataclass()
class CreateEntitlement:
    producer: str
    token: str

    @staticmethod
    def as_cdata(value: str) -> str:
        return f"<![CDATA[{str(value).replace(']]>', ']]]]><![CDATA[>')}]]>"

    request_body = ""

    body_line_item = Template(
        "<urn:lineItems>"
        "<urn:activationId>"
        "<urn:autoGenerate>true</urn:autoGenerate>"
        "</urn:activationId>"
        "<urn:description>$description</urn:description>"
        "<urn:product>"
        "<urn:primaryKeys>"
        "<urn:name>$product_name</urn:name>"
        "<urn:version>$product_version</urn:version>"
        "</urn:primaryKeys>"
        "</urn:product>"
        "<urn:licenseModel>"
        "<urn:primaryKeys>"
        "<urn:name>$license_model</urn:name>"
        "</urn:primaryKeys>"
        "</urn:licenseModel>"
        "<urn:orderId>$order_id</urn:orderId>"
        "<urn:numberOfCopies>$quantity</urn:numberOfCopies>"
        "<urn:startDate>$start_date</urn:startDate>"
        "<urn:isPermanent>false</urn:isPermanent>"
        "<urn:expirationDate>$end_date</urn:expirationDate>"
        "</urn:lineItems>"
    )

    perpetual_body_line_item = Template(
        "<urn:lineItems>"
        "<urn:activationId>"
        "<urn:autoGenerate>true</urn:autoGenerate>"
        "</urn:activationId>"
        "<urn:description>$description</urn:description>"
        "<urn:product>"
        "<urn:primaryKeys>"
        "<urn:name>$product_name</urn:name>"
        "<urn:version>$product_version</urn:version>"
        "</urn:primaryKeys>"
        "</urn:product>"
        "<urn:licenseModel>"
        "<urn:primaryKeys>"
        "<urn:name>$license_model</urn:name>"
        "</urn:primaryKeys>"
        "</urn:licenseModel>"
        "<urn:orderId>$order_id</urn:orderId>"
        "<urn:numberOfCopies>$quantity</urn:numberOfCopies>"
        "<urn:startDate>$start_date</urn:startDate>"
        "<urn:isPermanent>true</urn:isPermanent>"
        "</urn:lineItems>"
    )
    body = Template(
        "<urn:simpleEntitlement>"
        "<urn:entitlementId>"
        "<urn:id>$ent_id</urn:id>"
        "</urn:entitlementId>"
        "<urn:description>$description</urn:description>"
        "<urn:soldTo>$sold_to</urn:soldTo>"
        "$lines"
        "<urn:autoDeploy>$auto_deploy</urn:autoDeploy>"
        "<urn:allowPortalLogin>true</urn:allowPortalLogin>"
        "</urn:simpleEntitlement>"
        "<urn:opType>$operation</urn:opType>"
    )

    def get_line_item(self,
        product_name:str,
        product_version:str,
        description:str,
        license_model:str,
        quantity:str,
        order_id:str,
        start_date:str,
        end_date:str):
        return self.body_line_item.substitute(
            product_name=product_name,
            product_version=product_version,
            description=self.as_cdata(description),
            license_model=license_model,
            order_id=order_id,
            quantity=quantity,
            start_date=start_date,
            end_date=end_date,
            is_permanent=end_date ==""
        )

    def get_perpetual_line_item(self,
        product_name:str,
        product_version:str,
        description:str,
        license_model:str,
        quantity:str,
        order_id:str,
        start_date:str):
        return self.perpetual_body_line_item.substitute(
            product_name=product_name,
            product_version=product_version,
            description=self.as_cdata(description),
            license_model=license_model,
            order_id=order_id,
            quantity=quantity,
            start_date=start_date
        )

    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v10/EntitlementOrderService',
            endpoint='createSimpleEntitlementRequest',
            token=self.token,
            urn='urn:v10.webservices.operations.flexnet.com'
        )

    def execute(self,
        operation:str,
        ent_id: str,
        description :str,
        sold_to:str,
        lines: list[str],
        auto_deploy:bool) -> tuple[SoapRequest, Response | None]:
        request = self.get_request()

        return request, request.post(self.body.substitute(
            ent_id=ent_id,
            description=description,
            sold_to=sold_to,
            lines="".join(lines),
            auto_deploy=str(auto_deploy),
            operation=operation
        ))

    @staticmethod
    def get_failed_reason(xml: str | bytes) -> str | None:
        if xml:
            root = ET.fromstring(xml)

            ns = {
                "fn": "urn:v10.webservices.operations.flexnet.com"
            }

            reason = root.find(
                ".//fn:failedData/fn:failedSimpleEntitlement/fn:reason",
                ns
            )

            return reason.text if reason is not None else "no reason"
        else:
            return "no content"

@dataclass()
class UpdateEntitlement:
    producer: str
    token: str

    request_body = ""

    body = Template(
        "<urn:simpleEntitlement>"
        "<urn:entitlementIdentifier>"
        "<urn:primaryKeys>"
        "<urn:entitlementId>$ent_id</urn:entitlementId>"
        "</urn:primaryKeys>"
        "</urn:entitlementIdentifier>"
        "<urn:channelPartners>"
        "<urn:channelPartner>"
        "<urn:tierName>bo.constants.partnertiernames.endcustomer</urn:tierName>"
        "<urn:accountUnit>"
        "<urn:primaryKeys>"
        "<urn:id>$sold_to</urn:id>"
        "</urn:primaryKeys>"
        "</urn:accountUnit>"
        "<urn:currentOwner>true</urn:currentOwner>"
        "</urn:channelPartner>"
        "</urn:channelPartners>"
        "</urn:simpleEntitlement>"
    )



    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v10/EntitlementOrderService',
            version='v10',
            endpoint='updateSimpleEntitlementRequest',
            token=self.token
        )

    def execute(self, ent_id: str, sold_to: str, ) -> tuple[SoapRequest, Response]:
        request_body = self.body.substitute(
            ent_id=ent_id,
            sold_to=sold_to
        )

        request = self.get_request()
        return request, request.post(request_body)

    @staticmethod
    def get_failed_reason(xml: str | bytes) -> str | None:
        root = ET.fromstring(xml)

        ns = {
            "fn": "urn:v10.webservices.operations.flexnet.com"
        }

        reason = root.find(
            ".//fn:failedData/fn:failedSimpleEntitlement/fn:reason",
            ns
        )

        return reason.text if reason is not None else None

@dataclass()
class UpdateEntitlementState:
    producer: str
    token: str

    request_body = ""

    body = Template(
        "<urn:entitlement>"
        "<urn:entitlementIdentifier>"
        "<urn:primaryKeys>"
        "<urn:entitlementId>$entitlement_id</urn:entitlementId>"
        "</urn:primaryKeys>"
        "</urn:entitlementIdentifier>"
        "<urn:stateToSet>$state</urn:stateToSet>"
        "</urn:entitlement>"
    )

    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v10/EntitlementOrderService',
            # version='v10',
            endpoint='setEntitlementStateRequest',
            token=self.token,
            urn='urn:v10.webservices.operations.flexnet.com'
        )

    def execute(self, entitlement_id: str, state: str, ) -> tuple[SoapRequest, Response | None]:
        request_body = self.body.substitute(
            entitlement_id=entitlement_id,
            state=state
        )

        request = self.get_request()
        return request, request.post(request_body)

    @staticmethod
    def get_failed_reason(xml: str | bytes) -> str | None:
        root = ET.fromstring(xml)

        ns = {
            "fn": "urn:v10.webservices.operations.flexnet.com"
        }

        reason = root.find(
            ".//fn:failedData/fn:failedEntitlement/fn:reason",
            ns
        )

        return reason.text if reason is not None else None

