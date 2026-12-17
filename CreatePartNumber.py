from dataclasses import dataclass
from string import Template

from requests import Response

from SoapRequest import SoapRequest


@dataclass(frozen=True)
class CreatePartNumber:
    producer:str ###= 'flex1879-uat.flexnetoperations.com',
    token:str

    body = Template(
        "<urn:partNumber>"
        "<urn:partId>$sku</urn:partId>"
        "<urn:description>$description</urn:description>"
        "<urn:version>$version</urn:version>"
        "<urn:processSync>$sync</urn:processSync>"
        "</urn:partNumber>"
    )

    def get_request(self) -> SoapRequest:
        return SoapRequest(
            producer=self.producer,
            service='v4/ProductPackagingService',
            version='v4',
            endpoint='createPartNumberRequest',
            token=self.token
        )


    def execute_sync(self, sku:str, description:str) -> Response:
        return self.get_request().post(self.body.substitute(
            sku=sku,
            description=description,
            sync="true"
        ))

    # def execute_many(self, features:list[str]) -> Response:
    #     return self.get_request().post(self.body.substitute(
    #         features="".join(features)
    #     ))
