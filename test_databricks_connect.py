from databricks.connect import DatabricksSession

spark = DatabricksSession.builder.serverless(True).getOrCreate()

# Answer by workspace not my laptop
spark.sql("SELECT current_user() AS user, current_catalog() as catalog").show()

# A real computation on serverless compute
print(spark.range(1_000_000).selectExpr("sum(id) AS total").collect()[0].total)
