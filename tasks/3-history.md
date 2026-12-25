Add a reading history to the API. The client calls the API when a signed-in user opens an article, and the API records
it. The user can list their history, newest first, with the time each article was read, and can clear their whole history.

Add tests in the same style as the existing ones. Existing endpoints must keep working unchanged. When you are finished, `./sbtx -batch test` must pass.
