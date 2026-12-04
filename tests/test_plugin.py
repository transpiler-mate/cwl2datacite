# Copyright 2026 Terradue
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

import pytest
from pydantic import AnyUrl, ValidationError
from transpiler_mate.api import (
    AuthorRole,
    ContributorRole,
    CreativeWork,
    Organization,
    Person,
    PluginExecutionError,
    PluginFailureError,
    SoftwareApplication,
    TranspilerContext,
)

from cwl2datacite.plugin import CWL2DataCiteOptions, _to_contributor, _to_creator, cwl2datacite

if TYPE_CHECKING:
    from collections.abc import Callable

    from cwl2datacite.datacite_4_6_models import Creator


@pytest.mark.parametrize(
    "identifier",
    [
        None,
        "https://orcid.org/0000-0001-2345-6789",
        AnyUrl("https://orcid.org/0000-0001-2345-6789"),
    ],
)
@pytest.mark.parametrize("multiple_affiliations", [False, True])
def test_creator_preserves_scalar_identifiers_and_affiliations(
    identifier: str | AnyUrl | None, multiple_affiliations: bool
) -> None:
    organization = Organization(name="Example", identifier="https://ror.org/12345")
    author = Person(
        given_name="Ada",
        family_name="Lovelace",
        email="ada@example.org",
        identifier=identifier,
        affiliation=[organization, Organization(name="No identifier")]
        if multiple_affiliations
        else organization,
    )

    creator = _to_creator(author)

    if identifier is None:
        assert creator.name_identifiers is None
    else:
        assert creator.name_identifiers is not None
        assert len(creator.name_identifiers) == 1
        name_identifier = creator.name_identifiers[0]
        assert name_identifier.name_identifier == str(identifier)
        assert name_identifier.name_identifier_scheme == "ORCID"
        assert name_identifier.scheme_uri == AnyUrl("https://orcid.org")
    assert creator.affiliation is not None
    assert len(creator.affiliation) == 1
    affiliation = creator.affiliation[0]
    assert affiliation.affiliation_identifier == "https://ror.org/12345"
    assert affiliation.affiliation_identifier_scheme == "ROR"
    assert affiliation.scheme_uri == AnyUrl("https://ror.org")


@pytest.mark.parametrize("convert", [_to_creator, _to_contributor])
def test_full_name_without_name_parts(convert: Callable[[Person], Creator]) -> None:
    person = Person(name="Ada Lovelace", email="ada@example.org")
    result = convert(person).model_dump(by_alias=True, exclude_none=True)
    assert result["name"] == "Ada Lovelace"
    assert "givenName" not in result
    assert "familyName" not in result


def test_missing_publisher_is_rejected_before_writing(tmp_path: Path) -> None:
    metadata = SoftwareApplication.model_construct(publisher=None)
    context = TranspilerContext.model_construct(metadata=metadata)
    with pytest.raises(PluginFailureError, match=r"requires SoftwareApplication\.publisher"):
        cwl2datacite.execute(context, CWL2DataCiteOptions(output=tmp_path / "datacite.json"))
    assert not (tmp_path / "datacite.json").exists()


@pytest.fixture
def metadata() -> SoftwareApplication:
    return SoftwareApplication(
        name="Example workflow",
        description="A reproducible workflow.",
        date_created=date(2024, 3, 12),
        software_version="1.0.0",
        license=AnyUrl("https://spdx.org/licenses/MIT.html"),
        author=Person(name="Ada Lovelace", email="ada@example.org"),
        publisher=Organization(name="Example publisher"),
    )


def test_export_creates_parent_directories_and_serializes_metadata(
    metadata: SoftwareApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("cwl2datacite.plugin.time.time", lambda: 1704110400.0)
    output = tmp_path / "nested" / "datacite.json"

    cwl2datacite.execute(
        TranspilerContext.model_construct(metadata=metadata), CWL2DataCiteOptions(output=output)
    )

    document = json.loads(output.read_text())
    identifier = document.pop("identifiers")
    assert identifier[0]["identifierType"] == "URN"
    random_uuid_version = 4
    assert (
        UUID(identifier[0]["identifier"].removeprefix("urn:uuid:")).version == random_uuid_version
    )
    assert document == {
        "types": {"resourceType": "Example workflow", "resourceTypeGeneral": "Software"},
        "relatedIdentifiers": [],
        "titles": [{"title": "Example workflow"}],
        "descriptions": [
            {"description": "A reproducible workflow.", "descriptionType": "TechnicalInfo"}
        ],
        "publisher": {"name": "Example publisher"},
        "publicationYear": 2024,
        "dates": [
            {"date": "2024-01-01", "dateType": "Updated", "dateInformation": "New version release"}
        ],
        "rightsList": [
            {"rights": "https://spdx.org/licenses/MIT.html", "rightsIdentifierScheme": "SPDX"}
        ],
        "creators": [{"name": "Ada Lovelace", "nameType": "Personal"}],
    }


@pytest.mark.parametrize("multiple_people", [False, True])
def test_export_preserves_doi_related_identifiers_and_roles(
    metadata: SoftwareApplication, tmp_path: Path, multiple_people: bool
) -> None:
    person = Person(name="Grace Hopper", email="grace@example.org")
    author = AuthorRole(role_name="Author", author=person)
    contributor = ContributorRole(
        role_name="Supervisor",
        additional_type=AnyUrl("https://credit.niso.org/contributor-roles/supervision/"),
        contributor=person,
    )
    metadata.author = [author, person] if multiple_people else author
    metadata.contributor = [contributor, person] if multiple_people else contributor
    metadata.identifier = "10.1234/example"
    metadata.same_as = AnyUrl("https://doi.org/10.1234/original")
    output = tmp_path / "datacite.json"

    cwl2datacite.execute(
        TranspilerContext.model_construct(metadata=metadata), CWL2DataCiteOptions(output=output)
    )

    document = json.loads(output.read_text())
    assert document["doi"] == "10.1234/example"
    assert document["identifiers"] == [{"identifier": "10.1234/example", "identifierType": "DOI"}]
    assert document["relatedIdentifiers"] == [
        {
            "relatedIdentifier": "https://doi.org/10.1234/original",
            "relatedIdentifierType": "DOI",
            "relationType": "IsIdenticalTo",
            "resourceTypeGeneral": "Software",
        }
    ]
    expected_creator = {"name": "Grace Hopper", "nameType": "Personal"}
    assert document["creators"] == [expected_creator] * (2 if multiple_people else 1)
    expected_contributors = [{**expected_creator, "contributorType": "Supervisor"}]
    if multiple_people:
        expected_contributors.append({**expected_creator, "contributorType": "Other"})
    assert document["contributors"] == expected_contributors


@pytest.mark.parametrize(
    ("role", "expected_type"),
    [
        (None, "Other"),
        ("https://example.org/unknown-role", "Other"),
        ("https://credit.niso.org/contributor-roles/data-curation/", "DataCurator"),
        ("https://credit.niso.org/contributor-roles/conceptualization/", "Researcher"),
        ("https://credit.niso.org/contributor-roles/project-administration/", "ProjectManager"),
        ("https://credit.niso.org/contributor-roles/visualization/", "Producer"),
    ],
)
def test_contributor_role_mapping(role: str | None, expected_type: str) -> None:
    contributor = ContributorRole(
        role_name="Contributor",
        additional_type=AnyUrl(role) if role else None,
        contributor=Person(name="Ada Lovelace", email="ada@example.org"),
    )

    result = _to_contributor(contributor)

    assert result.name == "Ada Lovelace"
    assert result.contributor_type.value == expected_type


@pytest.mark.parametrize(
    ("license_name", "expected_rights"), [("MIT License", "MIT License"), (None, "MIT")]
)
def test_export_creative_work_license(
    metadata: SoftwareApplication, tmp_path: Path, license_name: str | None, expected_rights: str
) -> None:
    metadata.license = CreativeWork(
        name=license_name, identifier="MIT", url=AnyUrl("https://spdx.org/licenses/MIT.html")
    )
    output = tmp_path / "datacite.json"

    cwl2datacite.execute(
        TranspilerContext.model_construct(metadata=metadata), CWL2DataCiteOptions(output=output)
    )

    assert json.loads(output.read_text())["rightsList"] == [
        {
            "rights": expected_rights,
            "rightsURI": "https://spdx.org/licenses/MIT.html",
            "rightsIdentifier": "MIT",
            "rightsIdentifierScheme": "SPDX",
        }
    ]


def test_export_wraps_filesystem_errors(metadata: SoftwareApplication, tmp_path: Path) -> None:
    output = tmp_path / "datacite.json"
    output.mkdir()

    with pytest.raises(PluginExecutionError, match="An error occurred when serializing") as caught:
        cwl2datacite.execute(
            TranspilerContext.model_construct(metadata=metadata), CWL2DataCiteOptions(output=output)
        )

    assert str(output) in str(caught.value)
    assert isinstance(caught.value.__cause__, IsADirectoryError)
    assert list(output.iterdir()) == []


def test_options_default_output() -> None:
    assert CWL2DataCiteOptions.model_validate({}).output == Path("datacite.json")


def test_options_reject_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        CWL2DataCiteOptions.model_validate({"unknown": "value"})
