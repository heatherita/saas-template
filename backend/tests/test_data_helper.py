
def get_domain_names(domains):
    return {d['domain'] for d in domains}

#does not work currently
# def test_user_domains_exist_in_dummy_domains():
#     print("in test_user_domains_exist_in_dummy_domains")
#     domain_names = get_domain_names(dummy_domains)
#     for user in dummy_user_items:
#         assert user['domain'] in domain_names, f"User '{user['username']}' references unknown domain '{user['domain']}'"

# def test_add_idempotent(client):
#     r1 = client.post("/setup/add/domain/foo")
#     r2 = client.post("/setup/add/domain/foo")
#     assert r1.status_code == 200
#     assert r2.status_code in (200, 204)
#     # check only one domain row, one RAG dir
#     assert count_domains("foo") == 1
#
# def test_delete_preserves_admin(client):
#     client.post("/setup/add/domain/foo")
#     r = client.delete("/setup/delete/domain/foo")
#     assert r.status_code in (200, 204)
#     assert count_domains("foo") == 0
#     assert not os.path.exists(rag_dir("foo"))
#     assert user_exists("admin")  # still there!
#
# def test_delete_nonexistent_is_noop(client):
#     r = client.delete("/setup/delete/domain/doesnt_exist")
#     assert r.status_code in (200, 204)