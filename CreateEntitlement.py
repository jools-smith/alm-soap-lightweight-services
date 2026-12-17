from dataclasses import dataclass
from string import Template
from xml.etree import ElementTree as ET

from requests import Response

from SoapRequest import SoapRequest


@dataclass()
class CreateEntitlement:
    producer: str
    token: str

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

    body = Template(
        "<urn:simpleEntitlement>"
        "<urn:entitlementId>"
        "<urn:id>$ent_id</urn:id>"
        "</urn:entitlementId>"
        "<urn:description>$description</urn:description>"
        "<urn:soldTo>$sold_to</urn:soldTo>"
        "$lines"
        "<urn:autoDeploy>false</urn:autoDeploy>"
        "<urn:allowPortalLogin>true</urn:allowPortalLogin>"
        "</urn:simpleEntitlement>"
        "<urn:opType>CREATE_OR_UPDATE</urn:opType>"
    )

    def get_line_item(self, product_name, product_version, description, license_model, quantity, order_id, start_date, end_date):
        return self.body_line_item.substitute(
            product_name=product_name,
            product_version=product_version,
            description=description,
            license_model=license_model,
            order_id=order_id,
            quantity=quantity,
            start_date=start_date,
            end_date=end_date
        )


    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v10/EntitlementOrderService',
            version='v10',
            endpoint='createSimpleEntitlementRequest',
            token=self.token
        )

    def execute(self, ent_id: str, description :str, sold_to:str, lines: list[str], ) -> tuple[SoapRequest, Response]:
        request_body = self.body.substitute(
            ent_id=ent_id,
            description=description,
            sold_to=sold_to,
            lines="".join(lines)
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
