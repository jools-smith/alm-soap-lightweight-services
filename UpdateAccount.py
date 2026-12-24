from dataclasses import dataclass
from string import Template

from xml.etree import ElementTree as ET
from requests import Response

from SoapRequest import SoapRequest


@dataclass(frozen=True)
class UpdateAccount:
    producer:str
    token:str

    body = Template(
        "<urn:acctData>"
        "<urn:account>"
        "<urn:primaryKeys>"
        "<urn:id>$old_id</urn:id>"
        "</urn:primaryKeys>"
        "</urn:account>"
        "<urn:id>$new_id</urn:id>"
        "<urn:name><![CDATA[$name]]></urn:name>"
        "</urn:acctData>"
    )

    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v7/UserAcctHierarchyService',
            version='v7',
            endpoint='updateAccountRequest',
            token="rna_1d532555e9e08188072902dcbe3c860e5f4f67337158"
        )


    def execute(self,
        old_id:str,
        new_id:str,
        name:str) -> tuple[Response, SoapRequest]:

        request = self.get_request()
        return request.post(self.body.substitute(
            old_id=old_id,
            new_id=new_id,
            name=name)), request

    @staticmethod
    def get_failed_reason(xml: str | bytes) -> str | None:
        root = ET.fromstring(xml)

        ns = {
            "fn": "urn:v7.webservices.operations.flexnet.com"
        }

        reason = root.find(
            ".//fn:failedData/fn:failedAccount/fn:reason",
            ns
        )

        return reason.text if reason is not None else None

@dataclass(frozen=True)
class CreateAccount:
    producer: str
    token: str

    body = Template(
        "<urn:account>"
        "<urn:id>$account_id</urn:id>"
        "<urn:name><![CDATA[$account_name]]></urn:name>"
        "<urn:description>using web services</urn:description>"
        "<urn:visible>true</urn:visible>"
        "<urn:accountType>CUSTOMER</urn:accountType>"
        "</urn:account>"
        "<urn:opType>CREATE_OR_UPDATE</urn:opType>"
    )

    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v7/UserAcctHierarchyService',
            version='v7',
            endpoint='createAcctRequest',
            token="rna_1d532555e9e08188072902dcbe3c860e5f4f67337158"
        )

    def execute(self, account_id: str, account_name: str) -> tuple[Response, SoapRequest]:
        request = self.get_request()
        return request.post(self.body.substitute(
            account_id=account_id,
            account_name=account_name)
        ), request

    @staticmethod
    def get_failed_reason(xml: str | bytes) -> str | None:
        if xml:
            root = ET.fromstring(xml)

            ns = {
                "fn": "urn:v7.webservices.operations.flexnet.com"
            }

            reason = root.find(
                ".//fn:failedData/fn:failedAccount/fn:reason",
                ns
            )

            return reason.text if reason is not None else "no reason"
        else:
            return "no content"