from strawberry.fastapi import GraphQLRouter

from app.graphql.schema import schema


class ErrorHandlingGraphQLRouter(GraphQLRouter):
    async def process_result(self, request, result):
        data = await super().process_result(request, result)

        if result.errors:
            status_code = 200
            for error in result.errors:
                extensions = error.extensions or {}
                error_status = extensions.get("status_code")
                if not isinstance(error_status, int):
                    error_status = 400 if error.path is None else 500
                status_code = max(status_code, error_status)

            response = await self.get_sub_response(request)
            if response is not None:
                response.status_code = status_code

        return data


graphql_router = ErrorHandlingGraphQLRouter(schema, include_in_schema=False)
