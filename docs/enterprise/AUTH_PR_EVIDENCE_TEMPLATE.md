# Auth finding — PR evidence comment template (NE-2)

Use this template when posting **CC-AUTH-*** findings on pull requests. It aligns with Venruk EvidenceBadge and GA-3A reachability fields.

---

## Template (Markdown)

```markdown
### 🔐 {rule_id}: {title}

**Severity:** {severity} · **Confidence:** {confidence} · **CWE:** {cwe_id}

**Why this matters:** {one_line_impact}

**Location:** `{file_path}:{line}`

**Evidence**
- User-controlled input: `{source_expr}`
- Protected operation: `{sink_expr}`
- Reachability: `{reachability_status}` (`analysis_complete={analysis_complete}`)

**Recommended fix**
{fix_suggestion}

**Acceptance criteria**
- [ ] Auth decorator or FastAPI `Depends(get_current_user)` on route
- [ ] Object lookups scoped by `request.user` / tenant id
- [ ] Admin routes guarded by role policy
- [ ] Session cookies use `httponly=True`, `secure=True`, `samesite='Lax'`
```

---

## Field mapping

| Placeholder | Source |
|---|---|
| `reachability_status` | GA-3A attach path or `unverified` |
| `analysis_complete` | Scan snapshot boolean |
| `source_expr` | Auth rule metadata / taint source |
| `sink_expr` | Route handler or ORM lookup |

---

## Example

```markdown
### 🔐 CC-AUTH-003: IDOR — ORM get with user-controlled identifier

**Severity:** CRITICAL · **Confidence:** high · **CWE:** CWE-639

**Why this matters:** Any authenticated user can read another user's record by changing `id`.

**Location:** `api/profile.py:42`

**Evidence**
- User-controlled input: `request.args.get('id')`
- Protected operation: `User.query.get(user_id)`
- Reachability: `entrypoint:GET /profile → handler:get_profile` (`analysis_complete=true`)

**Recommended fix**
Scope lookup: `User.query.filter_by(id=user_id, tenant_id=current_user.tenant_id).first_or_404()`
```
