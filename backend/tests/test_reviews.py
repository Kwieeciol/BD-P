import pytest

from tests.helpers import assert_error

REASON = {'reason': 'Spam, user creates unfair competition.'}


@pytest.fixture
async def review(make_user, make_review, venue_id):
    author = await make_user()
    review_id = await make_review(author, await venue_id('Złoty Rożen'))
    return {'id': review_id, 'author': author}


async def test_delete_own_review(client, db, review):
    r = await client.delete(
        f'/reviews/{review["id"]}', headers=review['author']['headers']
    )

    assert r.status_code == 200, r.text
    assert not await db.fetchval(
        'SELECT is_active FROM reviews WHERE id = $1;', review['id']
    )
    assert not await db.fetchval(
        'SELECT bool_or(is_active) FROM review_scores WHERE review_id = $1;',
        review['id'],
    )


async def test_deleted_review_frees_slot_and_is_gone(client, review):
    headers = review['author']['headers']
    await client.delete(f'/reviews/{review["id"]}', headers=headers)

    again = await client.delete(f'/reviews/{review["id"]}', headers=headers)

    assert_error(again, 404, 'NOT_FOUND')


async def test_admin_can_delete_any_review(client, admin, review):
    r = await client.delete(f'/reviews/{review["id"]}', headers=admin['headers'])

    assert r.status_code == 200


async def test_cannot_delete_someone_elses_review(client, user, review):
    r = await client.delete(f'/reviews/{review["id"]}', headers=user['headers'])

    error = assert_error(r, 403, 'FORBIDDEN')
    assert error['message'] == 'You can only delete your own reviews.'


async def test_delete_review_not_found(client, user):
    assert_error(
        await client.delete('/reviews/99999', headers=user['headers']), 404, 'NOT_FOUND'
    )


async def test_delete_review_requires_auth(client, review):
    assert_error(await client.delete(f'/reviews/{review["id"]}'), 401, 'UNAUTHORIZED')


async def test_report_review(client, user, review):
    r = await client.post(
        f'/reviews/{review["id"]}/reports',
        headers=user['headers'],
        json={'reason': '   Offensive language in the comment.   '},
    )

    assert r.status_code == 201, r.text
    body = r.json()
    assert body['review_id'] == review['id']
    assert body['reason'] == 'Offensive language in the comment.'
    assert body['status'] == 'pending'


async def test_report_review_twice(client, user, review):
    url = f'/reviews/{review["id"]}/reports'
    await client.post(url, headers=user['headers'], json=REASON)

    r = await client.post(url, headers=user['headers'], json=REASON)

    assert_error(r, 409, 'REPORT_EXISTS')


async def test_cannot_report_own_review(client, review):
    r = await client.post(
        f'/reviews/{review["id"]}/reports',
        headers=review['author']['headers'],
        json=REASON,
    )

    assert_error(r, 403, 'FORBIDDEN')


async def test_cannot_report_hidden_review(client, db, user, review):
    await db.execute(
        "UPDATE reviews SET status = 'hidden' WHERE id = $1;", review['id']
    )

    r = await client.post(
        f'/reviews/{review["id"]}/reports', headers=user['headers'], json=REASON
    )

    assert_error(r, 404, 'NOT_FOUND')


async def test_report_review_not_found(client, user):
    r = await client.post(
        '/reviews/99999/reports', headers=user['headers'], json=REASON
    )

    assert_error(r, 404, 'NOT_FOUND')


@pytest.mark.parametrize(
    'payload, field',
    [
        ({'reason': 'too short'}, 'reason'),
        ({'reason': 'x' * 501}, 'reason'),
        ({**REASON, 'severity': 'high'}, 'severity'),
        ({}, 'reason'),
    ],
)
async def test_report_review_validation(client, user, review, payload, field):
    r = await client.post(
        f'/reviews/{review["id"]}/reports', headers=user['headers'], json=payload
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == field
