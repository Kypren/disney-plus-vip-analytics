import sys
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job
from awsgluedq.transforms import EvaluateDataQuality
from awsglue import DynamicFrame

def sparkSqlQuery(glueContext, query, mapping, transformation_ctx) -> DynamicFrame:
    for alias, frame in mapping.items():
        frame.toDF().createOrReplaceTempView(alias)
    result = spark.sql(query)
    return DynamicFrame.fromDF(result, glueContext, transformation_ctx)
args = getResolvedOptions(sys.argv, ['JOB_NAME'])
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session
job = Job(glueContext)
job.init(args['JOB_NAME'], args)

# Default ruleset used by all target nodes with data quality enabled
DEFAULT_DATA_QUALITY_RULESET = """
    Rules = [
        ColumnCount > 0
    ]
"""

# Script generated for node Amazon S3
AmazonS3_node1795713401795 = glueContext.create_dynamic_frame.from_options(format_options={"quoteChar": "\"", "withHeader": True, "separator": ",", "optimizePerformance": False}, connection_type="s3", format="csv", connection_options={"paths": ["s3://disney-project-2026/payments/"], "recurse": True}, transformation_ctx="AmazonS3_node1795713401795")

# Script generated for node SQL Query
SqlQuery11 = '''
SELECT
  accountid,
  COUNT(month) AS count_month,
  ROUND(SUM(CAST(amount AS DOUBLE)), 2) AS sum_amount
FROM payments
GROUP BY accountid
HAVING SUM(CAST(amount AS DOUBLE)) > 220
'''
SQLQuery_node1795713470003 = sparkSqlQuery(glueContext, query = SqlQuery11, mapping = {"payments":AmazonS3_node1795713401795}, transformation_ctx = "SQLQuery_node1795713470003")

# Script generated for node Amazon S3
EvaluateDataQuality().process_rows(frame=SQLQuery_node1795713470003, ruleset=DEFAULT_DATA_QUALITY_RULESET, publishing_options={"dataQualityEvaluationContext": "EvaluateDataQuality_node1795711625822", "enableDataQualityResultsPublishing": True}, additional_options={"dataQualityResultsPublishing.strategy": "BEST_EFFORT", "observations.scope": "ALL"})
AmazonS3_node1795713507448 = glueContext.write_dynamic_frame.from_options(frame=SQLQuery_node1795713470003, connection_type="s3", format="glueparquet", connection_options={"path": "s3://disney-project-2026/etl-output/", "partitionKeys": []}, format_options={"compression": "snappy"}, transformation_ctx="AmazonS3_node1795713507448")

job.commit()