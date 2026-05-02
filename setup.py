from setuptools import setup, find_packages

setup(
    name="llmgateway",
    version="1.0.0",
    description="Lightweight Multi-Backend LLM Unified API Gateway",
    author="LLMGateway",
    python_requires=">=3.9",
    packages=find_packages(),
    package_data={
        "llmgateway": [],
    },
    entry_points={
        "console_scripts": [
            "llmgateway=llmgateway.__main__:main",
        ],
    },
    extras_require={
        "yaml": ["PyYAML>=5.0"],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
