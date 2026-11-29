# API Stages

Stages are Gotenberg 9's ordered post-processing steps. Add them to a route with `add_stage()` or `add_stages()`, see [Stages](usage.md#stages) for the ordering rules and [Migrating from v1 to v2](migrating-to-v2.md#index-how-to-find-the-stage-for-x) for an index from task to stage.

::: gotenberg_client.stages.Stage
    handler: python

::: gotenberg_client.stages.StageFiles
    handler: python

::: gotenberg_client.stages.Merge
    handler: python

::: gotenberg_client.stages.Split
    handler: python

::: gotenberg_client.stages.Select
    handler: python

::: gotenberg_client.stages.Delete
    handler: python

::: gotenberg_client.stages.Insert
    handler: python

::: gotenberg_client.stages.Rotate
    handler: python

::: gotenberg_client.stages.Remediate
    handler: python

::: gotenberg_client.stages.Optimize
    handler: python

::: gotenberg_client.stages.Autotag
    handler: python

::: gotenberg_client.stages.SetMetadata
    handler: python

::: gotenberg_client.stages.SetBookmarks
    handler: python

::: gotenberg_client.stages.BookmarkEntry
    handler: python

::: gotenberg_client.stages.SetForm
    handler: python

::: gotenberg_client.stages.FlattenForm
    handler: python

::: gotenberg_client.stages.FlattenTransparency
    handler: python

::: gotenberg_client.stages.ConvertColors
    handler: python

::: gotenberg_client.stages.Redact
    handler: python

::: gotenberg_client.stages.RedactRegion
    handler: python

::: gotenberg_client.stages.Attach
    handler: python

::: gotenberg_client.stages.Detach
    handler: python

::: gotenberg_client.stages.StampText
    handler: python

::: gotenberg_client.stages.StampImage
    handler: python

::: gotenberg_client.stages.StampPdf
    handler: python

::: gotenberg_client.stages.Encrypt
    handler: python

::: gotenberg_client.stages.EncryptPermissions
    handler: python

::: gotenberg_client.stages.Decrypt
    handler: python

::: gotenberg_client.stages.Sign
    handler: python

::: gotenberg_client.stages.Timestamp
    handler: python

::: gotenberg_client.stages.Render
    handler: python
